from fastapi import FastAPI, HTTPException, Query, Depends, Security
from fastapi.security import APIKeyHeader
from fastapi.responses import JSONResponse
from typing import Optional
from pathlib import Path
import os

from dotenv import load_dotenv

from app.models import (
    SearchRequest, SearchResponse, SearchType, SafeSearch,
    SiteSearchFilter, AccountStatus, SeoPositionResult
)
from app.rotator import AccountRotator
from app.searcher import execute_search


load_dotenv()

API_KEY = os.getenv("API_KEY")
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str = Security(api_key_header)):
    if not API_KEY:
        return True
    if api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    return True


app = FastAPI(
    title="Google Search API Rotator",
    description="API for Google Custom Search with automatic account rotation",
    version="1.0.0"
)

config_path = Path(__file__).parent.parent / "config" / "accounts.json"
rotator = AccountRotator(str(config_path))


@app.get("/search", response_model=SearchResponse, dependencies=[Depends(verify_api_key)])
async def search(
    q: str = Query(..., description="Search query", min_length=1),
    num: int = Query(default=10, ge=1, le=10, description="Results per page (1-10)"),
    start: int = Query(default=1, ge=1, le=91, description="Start index for pagination"),
    search_type: Optional[SearchType] = Query(default=None, description="web or image"),
    date_restrict: Optional[str] = Query(
        default=None,
        description="Date filter: d[n]=days, w[n]=weeks, m[n]=months, y[n]=years"
    ),
    lr: Optional[str] = Query(default=None, description="Language: lang_es, lang_en"),
    gl: Optional[str] = Query(default=None, description="Geolocation: mx, es, us"),
    safe: Optional[SafeSearch] = Query(default=None, description="SafeSearch filter"),
    site_search: Optional[str] = Query(default=None, description="Restrict to domain"),
    site_search_filter: Optional[SiteSearchFilter] = Query(
        default=SiteSearchFilter.INCLUDE,
        description="Include or exclude site_search domain"
    ),
    file_type: Optional[str] = Query(default=None, description="File extension: pdf, doc"),
    exact_terms: Optional[str] = Query(default=None, description="Exact phrase required"),
    exclude_terms: Optional[str] = Query(default=None, description="Terms to exclude"),
    or_terms: Optional[str] = Query(default=None, description="Additional OR terms"),
    sort: Optional[str] = Query(default=None, description="Sort by: date"),
):
    account = rotator.get_available_account()
    if not account:
        raise HTTPException(
            status_code=429,
            detail="All accounts have reached their daily limit. Try again tomorrow."
        )

    request = SearchRequest(
        q=q,
        num=num,
        start=start,
        search_type=search_type,
        date_restrict=date_restrict,
        lr=lr,
        gl=gl,
        safe=safe,
        site_search=site_search,
        site_search_filter=site_search_filter,
        file_type=file_type,
        exact_terms=exact_terms,
        exclude_terms=exclude_terms,
        or_terms=or_terms,
        sort=sort
    )

    remaining = rotator.increment_usage(account["name"])

    response = await execute_search(
        request=request,
        api_key=account["api_key"],
        cx=account["cx"],
        account_name=account["name"],
        requests_remaining=remaining
    )

    return response


@app.get("/status", response_model=list[AccountStatus], dependencies=[Depends(verify_api_key)])
async def get_status():
    return rotator.get_all_status()


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "total_requests_remaining": rotator.get_total_remaining(),
        "accounts_count": len(rotator.accounts)
    }


@app.get("/seo/position", response_model=SeoPositionResult, dependencies=[Depends(verify_api_key)])
async def seo_position(
    q: str = Query(..., description="Search query (keyword to rank for)", min_length=1),
    target_domain: str = Query(..., description="Domain to find (e.g., example.com)"),
    max_pages: int = Query(default=10, ge=1, le=10, description="Max pages to search (1-10, each page = 1 request)"),
    lr: Optional[str] = Query(default=None, description="Language: lang_es, lang_en"),
    gl: Optional[str] = Query(default=None, description="Geolocation: mx, es, us"),
):
    """
    SEO Position Finder: Searches until it finds target_domain in results.
    Returns the exact position (1-100) where the domain appears.
    Stops searching as soon as domain is found to save requests.
    """
    target = target_domain.lower().replace("https://", "").replace("http://", "").replace("www.", "")
    requests_used = 0
    total_searched = 0

    for page in range(max_pages):
        account = rotator.get_available_account()
        if not account:
            raise HTTPException(
                status_code=429,
                detail="All accounts have reached their daily limit."
            )

        start_index = (page * 10) + 1
        request = SearchRequest(
            q=q,
            num=10,
            start=start_index,
            lr=lr,
            gl=gl
        )

        rotator.increment_usage(account["name"])
        requests_used += 1

        response = await execute_search(
            request=request,
            api_key=account["api_key"],
            cx=account["cx"],
            account_name=account["name"],
            requests_remaining=0
        )

        if not response.success:
            continue

        for idx, item in enumerate(response.items):
            total_searched += 1
            position = start_index + idx
            item_domain = item.display_link or ""
            item_domain = item_domain.lower().replace("www.", "")

            if target in item_domain or target in item.link.lower():
                return SeoPositionResult(
                    found=True,
                    position=position,
                    page=page + 1,
                    url=item.link,
                    title=item.title,
                    snippet=item.snippet,
                    total_results_searched=total_searched,
                    requests_used=requests_used,
                    query=q,
                    target_domain=target_domain
                )

    return SeoPositionResult(
        found=False,
        total_results_searched=total_searched,
        requests_used=requests_used,
        query=q,
        target_domain=target_domain
    )
