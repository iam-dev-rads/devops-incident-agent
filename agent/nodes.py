import json
import logging
import os
import asyncio
import time
import re
import traceback
import chromadb
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
from tavily import TavilyClient
import fastapi_poe as fp
from typing import List, Dict, Any
from agent.state import AgentState
from agent.prompts import (
    LOG_ANALYSIS_PROMPT,
    RUNBOOK_SEARCH_PROMPT,
    WEB_SEARCH_PROMPT,
    REASONING_PROMPT,
    REPORT_PROMPT
)
from config.settings import settings

# Configure logging
logger = logging.getLogger(__name__)

# Module-level tracking
_total_llm_calls = 0
_llm_errors = []
_chroma_collection = None
_tavily_client = None

def extract_json(text: str) -> dict:
    """
    Tries to extract and parse JSON from LLM output that might contain conversational filler.
    """
    text = text.strip()
    
    # 1. Try pure JSON first
    try:
        data = json.loads(text)
        logger.debug("JSON extracted - pure path")
        return data
    except json.JSONDecodeError:
        pass
        
    # 2. Try to find a { ... } block
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            logger.debug("JSON extracted - regex braces path")
            return data
        except json.JSONDecodeError:
            pass
            
    # 3. Try to find a [ ... ] block
    match = re.search(r'\[.*\]', text, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            logger.debug("JSON extracted - regex brackets path")
            return data
        except json.JSONDecodeError:
            pass
            
    # Failure
    logger.warning(f"Failed to extract JSON from text: {text[:200]}...")
    return {}

def truncate_text(text: str, max_chars: int = 1000) -> str:
    """Helper to truncate long strings for prompt safety."""
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "... [TRUNCATED]"

async def _call_poe(prompt: str) -> str:
    """Internal async helper to call Poe API via fastapi_poe."""
    message = fp.ProtocolMessage(
        role="user", 
        content=prompt
    )
    full_response = ""
    async for partial in fp.get_bot_response(
        messages=[message],
        bot_name=settings.llm_model_name,
        api_key=settings.poe_api_key,
    ):
        if hasattr(partial, "text"):
            full_response += partial.text
    
    # Safety guard: force retry if empty
    if not full_response.strip():
        raise ValueError("Empty response from Poe API")
        
    return full_response.strip()

def call_llm(prompt: str, timeout: int = 60) -> str:
    """
    Calls the Poe API synchronously with retry logic and token estimation.
    """
    global _total_llm_calls
    _total_llm_calls += 1
    
    # Token estimation
    estimated_tokens = len(prompt.split()) * 1.3
    logger.debug(f"est_tokens: {estimated_tokens}")
    logger.info(f"LLM Call #{_total_llm_calls} initiated")
    
    logger.debug(f"Calling LLM with model: {settings.llm_model_name}")
    
    max_attempts = 3
    retry_delay = 2
    
    for attempt in range(1, max_attempts + 1):
        try:
            # Run the async helper synchronously with a timeout
            logger.debug(f"LLM Call attempt {attempt} with prompt length: {len(prompt)} chars")
            response_text = asyncio.run(asyncio.wait_for(_call_poe(prompt), timeout=timeout))
            
            response_text = response_text.strip()
            logger.debug(f"LLM Response length: {len(response_text)} chars")
            return response_text
            
        except asyncio.TimeoutError:
            logger.warning(f"LLM Call attempt {attempt} timed out after {timeout}s")
            if attempt == max_attempts:
                _llm_errors.append(f"Attempt {attempt}: Timeout after {timeout}s")
            time.sleep(retry_delay)
        except Exception as e:
            error_msg = f"{type(e).__name__}: {str(e)}"
            logger.warning(f"LLM Call attempt {attempt} failed: {error_msg}")
            logger.debug(traceback.format_exc())
            if attempt < max_attempts:
                time.sleep(retry_delay)
            else:
                logger.error(f"LLM Call failed after {max_attempts} attempts: {error_msg}")
                _llm_errors.append(f"Attempt {attempt}: {error_msg}")
                
    return ""

def _seed_runbooks_if_empty(collection: chromadb.Collection) -> None:
    """
    Seeds the ChromaDB collection with sample production runbooks if it is empty.
    """
    if collection.count() == 0:
        logger.info("ChromaDB collection empty. Seeding with sample runbooks.")
        
        runbooks = [
            {
                "id": "RB-001",
                "document": "PostgreSQL High CPU: Check pg_stat_activity for long running queries. Run: SELECT pid, query, state FROM pg_stat_activity WHERE state != 'idle'; Kill blocking queries with pg_terminate_backend. Check autovacuum settings.",
                "metadata": {"service": "postgres", "severity": "high", "title": "PostgreSQL High CPU Runbook"}
            },
            {
                "id": "RB-002",
                "document": "Redis Connection Refused: Verify Redis service is running with systemctl status redis. Check maxmemory policy. Review redis.conf for bind settings. Check firewall rules on port 6379.",
                "metadata": {"service": "redis", "severity": "critical", "title": "Redis Connection Refused Runbook"}
            },
            {
                "id": "RB-003",
                "document": "Kubernetes Pod CrashLoopBackOff: Run kubectl describe pod <name> to check events. Review logs with kubectl logs. Check resource limits and requests. Verify ConfigMap and Secret mounts. Check liveness probe configuration.",
                "metadata": {"service": "kubernetes", "severity": "critical", "title": "K8s CrashLoopBackOff Runbook"}
            },
            {
                "id": "RB-004",
                "document": "API Gateway 5xx Errors: Check upstream service health endpoints. Review Nginx error logs at /var/log/nginx/error.log. Verify SSL certificate expiry. Check rate limiting configuration. Review load balancer health checks.",
                "metadata": {"service": "api-gateway", "severity": "high", "title": "API Gateway 5xx Runbook"}
            },
            {
                "id": "RB-005",
                "document": "Disk Space Critical: Run df -h to identify full partitions. Use du -sh /* to find large directories. Clear old logs in /var/log. Remove unused Docker images with docker system prune. Check for core dump files.",
                "metadata": {"service": "infrastructure", "severity": "critical", "title": "Disk Space Critical Runbook"}
            }
        ]
        
        collection.add(
            ids=[rb["id"] for rb in runbooks],
            documents=[rb["document"] for rb in runbooks],
            metadatas=[rb["metadata"] for rb in runbooks]
        )
        logger.info(f"Seeded {len(runbooks)} runbooks into ChromaDB.")

def _get_chroma_collection():
    """
    Initializes and returns the ChromaDB collection lazily.
    """
    global _chroma_collection
    if _chroma_collection is None:
        try:
            client = chromadb.PersistentClient(path="./chroma_db")
            _chroma_collection = client.get_or_create_collection(
                name="runbooks",
                metadata={"hnsw:space": "cosine"}
            )
            _seed_runbooks_if_empty(_chroma_collection)
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise
    return _chroma_collection

def search_runbooks(query: str) -> List[Dict]:
    """
    Queries the ChromaDB collection for the top 3 relevant runbook documents.
    """
    try:
        collection = _get_chroma_collection()
        results = collection.query(
            query_texts=[query],
            n_results=3,
            include=["documents", "metadatas", "distances"]
        )
        
        formatted_results = []
        if results and results["ids"][0]:
            count = len(results["ids"][0])
            logger.debug(f"ChromaDB search found {count} results for query: {query}")
            
            for i in range(count):
                formatted_results.append({
                    "id": results["ids"][0][i],
                    "content": results["documents"][0][i],
                    "score": results["distances"][0][i],
                    "metadata": results["metadatas"][0][i]
                })
            
            if formatted_results:
                top = formatted_results[0]
                logger.debug(f"Top Runbook: {top['id']} (score: {top['score']:.4f})")
                
        return formatted_results
        
    except Exception as e:
        logger.error(f"ChromaDB search failed: {e}")
        return []

def _get_tavily_client() -> TavilyClient:
    """
    Initializes and returns the Tavily client lazily.
    """
    global _tavily_client
    if _tavily_client is None:
        try:
            _tavily_client = TavilyClient(api_key=settings.tavily_api_key)
        except Exception as e:
            logger.error(f"Failed to initialize Tavily client: {e}")
            raise
    return _tavily_client

def search_web(query: str) -> List[Dict]:
    """
    Searches the web using Tavily for actionable incident resolution steps.
    """
    try:
        client = _get_tavily_client()
        
        logger.debug(f"Tavily search starting for query: {query}")
        # Tavily rate limit protection
        time.sleep(1)
        
        response = client.search(
            query=query,
            search_depth="advanced",
            max_results=5,
            include_answer=True,
            include_raw_content=False
        )
        
        results = []
        
        # 1. Add direct answer if present
        answer = response.get("answer")
        if answer:
            results.append({
                "title": "Tavily Direct Answer",
                "url": "",
                "content": answer,
                "score": 1.0
            })
            
        # 2. Add search results
        search_results = response.get("results", [])
        for res in search_results:
            results.append({
                "title": res.get("title", "No Title"),
                "url": res.get("url", ""),
                "content": res.get("content", ""),
                "score": res.get("score", 0.0)
            })
            
        count = len(results)
        logger.info(f"Tavily search found {count} results")
        if count > 0:
            logger.debug(f"First result: {results[0]['title']}")
            
        return results
        
    except Exception as e:
        logger.error(f"Tavily search failed: {str(e)}")
        return []

# --- GRAPH NODES ---

def analyze_logs_node(state: AgentState) -> dict:
    """
    Analyzes raw logs to identify the affected service and error patterns.
    """
    logger.info("Node: analyze_logs_node - Starting log analysis")
    
    incident_description = state.get("incident_description", "")
    raw_logs = state.get("raw_logs", "")
    
    prompt = LOG_ANALYSIS_PROMPT.format(
        incident_description=incident_description,
        raw_logs=raw_logs
    )
    
    try:
        response = call_llm(prompt)
        analysis = extract_json(response)
        
        return {
            "affected_service": analysis.get("affected_service", "unknown"),
            "log_patterns": analysis.get("log_patterns", []),
            "detected_severity": analysis.get("detected_severity", "high"),
            "log_summary": analysis.get("log_summary", "Analyzed logs successfully"),
            "tools_used": state.get("tools_used", []) + ["log_analyzer"],
            "llm_calls": state.get("llm_calls", 0) + 1
        }
    except Exception as e:
        logger.error(f"Error in analyze_logs_node: {e}")
        return {
            "affected_service": "unknown",
            "detected_severity": "high",
            "log_summary": "Log analysis failed",
            "errors": state.get("errors", []) + [str(e)],
            "tools_used": state.get("tools_used", []) + ["log_analyzer"],
            "llm_calls": state.get("llm_calls", 0) + 1
        }

def search_runbooks_node(state: AgentState) -> dict:
    """
    Searches internal runbooks based on the identified issue.
    """
    logger.info("Node: search_runbooks_node - Searching internal runbooks")
    
    affected_service = state.get("affected_service", "unknown")
    log_summary = state.get("log_summary", "")
    detected_severity = state.get("detected_severity", "high")
    
    prompt = RUNBOOK_SEARCH_PROMPT.format(
        affected_service=affected_service,
        log_summary=log_summary,
        detected_severity=detected_severity
    )
    
    try:
        query = call_llm(prompt).strip()
        results = search_runbooks(query)
        
        update = {
            "runbook_results": results,
            "tools_used": state.get("tools_used", []) + ["runbook_search"],
            "llm_calls": state.get("llm_calls", 0) + 1
        }
        
        if results:
            update["top_runbook_id"] = results[0].get("runbook_id")
            update["runbook_content"] = results[0].get("content", "")
            update["top_runbook_score"] = results[0].get("score", 0.0)
        else:
            update["runbook_content"] = ""
            
        return update
    except Exception as e:
        logger.error(f"Error in search_runbooks_node: {e}")
        return {
            "runbook_content": "",
            "errors": state.get("errors", []) + [str(e)],
            "tools_used": state.get("tools_used", []) + ["runbook_search"],
            "llm_calls": state.get("llm_calls", 0) + 1
        }

def web_search_node(state: AgentState) -> dict:
    """
    Conditionally searches the web if the severity is critical or runbooks are missing.
    """
    logger.info("Node: web_search_node - Checking for web search necessity")
    
    detected_severity = state.get("detected_severity", "low")
    runbook_content = state.get("runbook_content", "")
    affected_service = state.get("affected_service", "unknown")
    
    if detected_severity == "critical" or not runbook_content:
        logger.info("Node: web_search_node - Triggering web search")
        try:
            # Tavily query truncation (max 400 chars)
            search_query = f"{affected_service} {state.get('log_summary', '')} solution"
            search_query = truncate_text(search_query, 350)
            
            results = search_web(search_query)
            
            prompt = WEB_SEARCH_PROMPT.format(
                affected_service=affected_service,
                web_results=truncate_text(json.dumps(results), 5000)
            )
            
            summary = call_llm(prompt)
            
            return {
                "web_search_used": True,
                "web_results": results,
                "web_summary": summary,
                "tools_used": state.get("tools_used", []) + ["web_search"],
                "llm_calls": state.get("llm_calls", 0) + 1
            }
        except Exception as e:
            logger.error(f"Error in web_search_node: {e}")
            return {
                "web_search_used": True,
                "web_summary": "Web search failed",
                "errors": state.get("errors", []) + [str(e)],
                "tools_used": state.get("tools_used", []) + ["web_search"],
                "llm_calls": state.get("llm_calls", 0) + 1
            }
    else:
        logger.info("Node: web_search_node - Skipping web search")
        return {
            "web_search_used": False,
            "web_summary": ""
        }

def reason_and_plan_node(state: AgentState) -> dict:
    """
    Synthesizes all findings to determine root cause and remediation steps.
    """
    logger.info("Node: reason_and_plan_node - Synthesizing findings")
    
    prompt = REASONING_PROMPT.format(
        incident_id=state.get("incident_id", "unknown"),
        affected_service=state.get("affected_service", "unknown"),
        detected_severity=state.get("detected_severity", "high"),
        log_summary=truncate_text(state.get("log_summary", ""), 1000),
        runbook_content=truncate_text(state.get("runbook_content", ""), 2000),
        web_summary=truncate_text(state.get("web_summary", ""), 1000)
    )
    
    try:
        # Increase timeout for complex reasoning
        raw_response = call_llm(prompt, timeout=60)
        analysis = extract_json(raw_response)
        
        return {
            "llm_reasoning": raw_response,
            "structured_analysis": analysis,
            "should_escalate": analysis.get("escalate", False),
            "escalation_reason": analysis.get("escalation_reason"),
            "tools_used": state.get("tools_used", []) + ["reasoning"],
            "llm_calls": state.get("llm_calls", 0) + 1
        }
    except Exception as e:
        logger.error(f"Error in reason_and_plan_node: {e}")
        return {
            "structured_analysis": {},
            "should_escalate": True,
            "escalation_reason": "Reasoning failed",
            "errors": state.get("errors", []) + [str(e)],
            "tools_used": state.get("tools_used", []) + ["reasoning"],
            "llm_calls": state.get("llm_calls", 0) + 1
        }

def generate_report_node(state: AgentState) -> dict:
    """
    Generates a markdown report and saves it to a file.
    """
    logger.info("Node: generate_report_node - Generating final report")
    
    incident_id = state.get("incident_id", "unknown")
    structured_analysis = state.get("structured_analysis", {})
    
    prompt = REPORT_PROMPT.format(
        incident_id=incident_id,
        affected_service=state.get("affected_service", "unknown"),
        detected_severity=state.get("detected_severity", "high"),
        root_cause_summary=structured_analysis.get("root_cause_summary", "Unknown"),
        remediation_steps=json.dumps(structured_analysis.get("remediation_steps", [])),
        runbooks_referenced=state.get("top_runbook_id", "None"),
        escalate=state.get("should_escalate", False),
        escalation_reason=state.get("escalation_reason", "None"),
        confidence_score=structured_analysis.get("confidence_score", 0.0),
        web_search_used=state.get("web_search_used", False)
    )
    
    try:
        report_markdown = call_llm(prompt)
        
        # Save to file
        output_dir = "agent_traces"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        file_path = os.path.join(output_dir, f"{incident_id}_report.md")
        with open(file_path, "w") as f:
            f.write(report_markdown)
            
        return {
            "report_markdown": report_markdown,
            "report_path": file_path,
            "tools_used": state.get("tools_used", []) + ["reporter"],
            "llm_calls": state.get("llm_calls", 0) + 1
        }
    except Exception as e:
        logger.error(f"Error in generate_report_node: {e}")
        return {
            "report_path": "",
            "errors": state.get("errors", []) + [str(e)],
            "tools_used": state.get("tools_used", []) + ["reporter"],
            "llm_calls": state.get("llm_calls", 0) + 1
        }
