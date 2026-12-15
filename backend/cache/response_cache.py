"""Permission-aware response caching for Nexora RAG."""
import csv
import hashlib
import io
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / '.env')

from backend.cache.redis_cache import (
    generate_cache_key, get_cache, set_cache
)
from backend.cache.cache_metrics import record_cache_event
from backend.guardrails.input_guard import validate_input
from backend.rag.rag_pipeline import generate_answer

logger = logging.getLogger(__name__)
RESPONSE_CACHE_ENABLED = os.getenv('RESPONSE_CACHE_ENABLED', 'false').strip().lower() == 'true'
RESPONSE_TTL = int(os.getenv('RESPONSE_CACHE_TTL_SECONDS', '300'))
if RESPONSE_TTL <= 0:
    raise ValueError('RESPONSE_CACHE_TTL_SECONDS must be positive')
MANIFEST_PATH = PROJECT_ROOT / 'data' / 'manifest.csv'
DEPARTMENTS = {'engineering', 'hr', 'it', 'operations', 'support'}


def load_permissions(manifest_bytes=None):
    if manifest_bytes is None:
        manifest_bytes = MANIFEST_PATH.read_bytes()
    reader = csv.DictReader(io.StringIO(manifest_bytes.decode('utf-8-sig')))
    required = {'doc_id', 'status', 'access_level', 'department'}
    if not required.issubset(reader.fieldnames or []):
        raise ValueError('Manifest missing permission columns')
    permissions = {}
    for row in reader:
        doc_id = row['doc_id']
        if not doc_id or doc_id in permissions:
            raise ValueError('Missing or duplicate manifest doc_id')
        permissions[doc_id] = row
    return permissions


def validate_sources(response, department, permissions):
    if department not in DEPARTMENTS or not isinstance(response, dict):
        return False
    if not isinstance(response.get('answer'), str) or not response['answer'].strip():
        return False
    sources = response.get('sources')
    if not isinstance(sources, list) or not sources:
        return False
    for source in sources:
        if not isinstance(source, dict) or not isinstance(source.get('doc_id'), str):
            return False
        document = permissions.get(source['doc_id'])
        if not document or document.get('status') != 'active':
            return False
        access = document.get('access_level')
        if access == 'all_employees':
            continue
        if access == 'department_restricted' and document.get('department') == department:
            continue
        return False
    return True


def cached_answer(question, department, owner_id, conversation_id=None):
    """Only cache eligible standalone requests, after input validation.

    Authenticated identity must be supplied by the protected API, not by clients.
    The normal RAG pipeline remains responsible for fresh-answer authorization.
    """
    validation = validate_input(question)
    is_valid = validation[0] if isinstance(validation, tuple) and validation else validation
    if is_valid is not True:
        record_cache_event('bypasses')
        logger.warning('Input validation failed; bypassing cache')
        return generate_answer(question=question, department=department)

    if (not RESPONSE_CACHE_ENABLED or conversation_id is not None
            or not owner_id or department not in DEPARTMENTS):
        record_cache_event('bypasses')
        logger.info('Response cache BYPASS')
        return generate_answer(question=question, department=department)

    try:
        manifest_bytes = MANIFEST_PATH.read_bytes()
        manifest_version = hashlib.sha256(manifest_bytes).hexdigest()
        permissions = load_permissions(manifest_bytes)
    except (OSError, KeyError, csv.Error, UnicodeError, ValueError):
        record_cache_event('bypasses')
        logger.warning('Manifest unavailable or invalid; bypassing cache')
        return generate_answer(question=question, department=department)

    cache_key = generate_cache_key(namespace='response', data={
        'question': question,
        'department': department,
        'owner_id': owner_id,
        'model': os.getenv('OPENAI_CHAT_MODEL'),
        'knowledge_version': manifest_version,
        'pipeline_version': os.getenv('RAG_CACHE_VERSION', '3'),
    })

    cached_response = get_cache(cache_key)
    if validate_sources(cached_response, department, permissions):
        record_cache_event('hits')
        logger.info('Response cache HIT')
        return cached_response

    if cached_response is not None:
        logger.warning('Cached response failed source validation')
    record_cache_event('misses')
    logger.info('Response cache MISS')
    response = generate_answer(question=question, department=department)
    if validate_sources(response, department, permissions):
        if set_cache(cache_key, response, ttl=RESPONSE_TTL):
            logger.info('Response stored in Redis')
    else:
        logger.info('Response not eligible for caching')
    return response
