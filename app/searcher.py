import httpx
from typing import Optional
from app.models import SearchRequest, SearchResponse, SearchResult


GOOGLE_API_URL = "https://www.googleapis.com/customsearch/v1"


async def execute_search(
    request: SearchRequest,
    api_key: str,
    cx: str,
    account_name: str,
    requests_remaining: int
) -> SearchResponse:
    params = {
        "key": api_key,
        "cx": cx,
        "q": request.q,
        "num": request.num,
        "start": request.start,
    }

    if request.search_type and request.search_type.value == "image":
        params["searchType"] = "image"

    if request.date_restrict:
        params["dateRestrict"] = request.date_restrict

    if request.lr:
        params["lr"] = request.lr

    if request.gl:
        params["gl"] = request.gl

    if request.safe:
        params["safe"] = request.safe.value

    if request.site_search:
        params["siteSearch"] = request.site_search
        params["siteSearchFilter"] = request.site_search_filter.value

    if request.file_type:
        params["fileType"] = request.file_type

    if request.exact_terms:
        params["exactTerms"] = request.exact_terms

    if request.exclude_terms:
        params["excludeTerms"] = request.exclude_terms

    if request.or_terms:
        params["orTerms"] = request.or_terms

    if request.sort:
        params["sort"] = request.sort

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(GOOGLE_API_URL, params=params)
            data = response.json()

        if response.status_code != 200:
            error_msg = data.get("error", {}).get("message", "Unknown error")
            return SearchResponse(
                success=False,
                account_used=account_name,
                error=error_msg,
                requests_remaining_today=requests_remaining
            )

        items = []
        for item in data.get("items", []):
            items.append(SearchResult(
                title=item.get("title", ""),
                link=item.get("link", ""),
                snippet=item.get("snippet", ""),
                display_link=item.get("displayLink"),
                formatted_url=item.get("formattedUrl")
            ))

        search_info = data.get("searchInformation", {})
        return SearchResponse(
            success=True,
            account_used=account_name,
            total_results=search_info.get("formattedTotalResults"),
            search_time=search_info.get("searchTime"),
            items=items,
            requests_remaining_today=requests_remaining
        )

    except httpx.TimeoutException:
        return SearchResponse(
            success=False,
            account_used=account_name,
            error="Request timeout",
            requests_remaining_today=requests_remaining
        )
    except Exception as e:
        return SearchResponse(
            success=False,
            account_used=account_name,
            error=str(e),
            requests_remaining_today=requests_remaining
        )
