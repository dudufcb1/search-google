from pydantic import BaseModel, Field
from typing import Optional, Literal
from enum import Enum


class SearchType(str, Enum):
    WEB = "web"
    IMAGE = "image"


class SafeSearch(str, Enum):
    ACTIVE = "active"
    OFF = "off"


class SiteSearchFilter(str, Enum):
    INCLUDE = "i"
    EXCLUDE = "e"


class SearchRequest(BaseModel):
    q: str = Field(..., description="Search query", min_length=1)
    num: int = Field(default=10, ge=1, le=10, description="Results per page (1-10)")
    start: int = Field(default=1, ge=1, le=91, description="Start index for pagination")
    search_type: Optional[SearchType] = Field(default=None, description="web or image")
    date_restrict: Optional[str] = Field(
        default=None,
        description="Date filter: d[n]=days, w[n]=weeks, m[n]=months, y[n]=years. Ex: d1, w2, m3"
    )
    lr: Optional[str] = Field(default=None, description="Language: lang_es, lang_en, lang_pt")
    gl: Optional[str] = Field(default=None, description="Geolocation: mx, es, us, co")
    safe: Optional[SafeSearch] = Field(default=None, description="SafeSearch filter")
    site_search: Optional[str] = Field(default=None, description="Restrict to domain")
    site_search_filter: Optional[SiteSearchFilter] = Field(
        default=SiteSearchFilter.INCLUDE,
        description="Include or exclude site_search domain"
    )
    file_type: Optional[str] = Field(default=None, description="File extension: pdf, doc, xls")
    exact_terms: Optional[str] = Field(default=None, description="Exact phrase required")
    exclude_terms: Optional[str] = Field(default=None, description="Terms to exclude")
    or_terms: Optional[str] = Field(default=None, description="Additional OR terms")
    sort: Optional[str] = Field(default=None, description="Sort by: date")


class SearchResult(BaseModel):
    title: str
    link: str
    snippet: str
    display_link: Optional[str] = None
    formatted_url: Optional[str] = None


class SearchResponse(BaseModel):
    success: bool
    account_used: str
    total_results: Optional[str] = None
    search_time: Optional[float] = None
    items: list[SearchResult] = []
    error: Optional[str] = None
    requests_remaining_today: int = 0


class AccountStatus(BaseModel):
    name: str
    requests_today: int
    requests_remaining: int
    available: bool


class SeoPositionResult(BaseModel):
    found: bool
    position: Optional[int] = None
    page: Optional[int] = None
    url: Optional[str] = None
    title: Optional[str] = None
    snippet: Optional[str] = None
    total_results_searched: int
    requests_used: int
    query: str
    target_domain: str
