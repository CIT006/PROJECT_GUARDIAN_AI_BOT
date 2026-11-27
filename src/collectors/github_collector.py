"""
GitHub Metadata Collector Module for Project Guardian AI.
Fetches repository metadata, commits, issues, and workflow runs via read-only GitHub REST API.
"""
from __future__ import annotations
import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import urllib.error
import urllib.parse
import urllib.request

from src.security.sanitizer import sanitize_dict_or_list, sanitize_text, truncate_text

logger = logging.getLogger(__name__)


@dataclass
class CommitSummary:
    sha: str
    message: str
    author: str
    timestamp: str
    changed_files_count: int = 0
    additions: int = 0
    deletions: int = 0


@dataclass
class IssueSummary:
    number: int
    title: str
    state: str
    created_at: str
    updated_at: str
    is_pull_request: bool = False
    labels: List[str] = field(default_factory=list)
    body_excerpt: str = ""


@dataclass
class WorkflowRunSummary:
    id: int
    name: str
    status: str
    conclusion: Optional[str]
    event: str
    branch: str
    commit_sha: str
    created_at: str
    updated_at: str
    failure_summary: Optional[str] = None


@dataclass
class RepositoryMetadataReport:
    repository: str
    description: Optional[str]
    default_branch: str
    collected_at_utc: str
    recent_commits: List[Dict[str, Any]] = field(default_factory=list)
    open_issues: List[Dict[str, Any]] = field(default_factory=list)
    recent_workflows: List[Dict[str, Any]] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    sanitization_applied: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)


class GitHubCollector:
    """
    Read-only GitHub REST API collector.
    Never executes shell commands, never modifies repositories, never downloads full source code trees.
    """

    def __init__(
        self,
        github_token: str = "",
        max_commits: int = 10,
        max_issues: int = 10,
        max_workflow_runs: int = 5,
        max_log_excerpt_chars: int = 1500,
        request_timeout_seconds: float = 10.0,
    ):
        self.github_token = github_token.strip() if github_token else ""
        self.max_commits = max(1, min(max_commits, 50))
        self.max_issues = max(1, min(max_issues, 50))
        self.max_workflow_runs = max(1, min(max_workflow_runs, 20))
        self.max_log_excerpt_chars = max(100, min(max_log_excerpt_chars, 5000))
        self.request_timeout_seconds = request_timeout_seconds
        self.api_base = "https://api.github.com"

    def _get_headers(self) -> Dict[str, str]:
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "ProjectGuardianAI-Collector/1.0",
        }
        if self.github_token:
            headers["Authorization"] = f"token {self.github_token}"
        return headers

    def _execute_api_get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Executes a safe, read-only HTTP GET request against the GitHub REST API.
        Never calls any HTTP method other than GET.
        """
        url = f"{self.api_base}/{path.lstrip('/')}"
        if params:
            query_string = urllib.parse.urlencode(params)
            url = f"{url}?{query_string}"

        req = urllib.request.Request(url, headers=self._get_headers(), method="GET")

        try:
            with urllib.request.urlopen(req, timeout=self.request_timeout_seconds) as response:
                status_code = response.getcode()
                raw_body = response.read().decode("utf-8")
                data = json.loads(raw_body)
                return {"status": status_code, "data": data, "error": None}
        except urllib.error.HTTPError as e:
            error_body = ""
            try:
                error_body = e.read().decode("utf-8")
            except Exception:
                pass
            return {
                "status": e.code,
                "data": None,
                "error": f"HTTP {e.code}: {e.reason}",
                "error_detail": error_body,
            }
        except urllib.error.URLError as e:
            return {"status": 0, "data": None, "error": f"Network error: {str(e.reason)}"}
        except TimeoutError:
            return {"status": 0, "data": None, "error": "Request timed out"}
        except Exception as e:
            return {"status": 0, "data": None, "error": f"Unexpected error: {str(e)}"}

    def collect_repository(self, owner_repo: str) -> RepositoryMetadataReport:
        """
        Orchestrates metadata collection for a given repository (e.g. 'owner/repo').
        Returns a sanitized RepositoryMetadataReport.
        """
        collected_at = datetime.now(timezone.utc).isoformat()
        warnings: List[str] = []

        if not owner_repo or "/" not in owner_repo:
            return RepositoryMetadataReport(
                repository=owner_repo,
                description=None,
                default_branch="unknown",
                collected_at_utc=collected_at,
                warnings=["Invalid repository format. Expected 'owner/repo'."],
                sanitization_applied=True,
            )

        # 1. Fetch Repository Info
        repo_resp = self._execute_api_get(f"repos/{owner_repo}")
        if repo_resp.get("error"):
            status = repo_resp.get("status")
            err_msg = repo_resp.get("error")
            if status == 404:
                warnings.append(f"Repository '{owner_repo}' not found (404). Check spelling or ensure read token is set for private repositories.")
            elif status == 401:
                warnings.append("GitHub API 401 Unauthorized. The provided GitHub token is invalid or expired.")
            elif status == 403:
                warnings.append("GitHub API 403 Forbidden. Rate limit exceeded or access forbidden for this token.")
            elif status == 429:
                warnings.append("GitHub API 429 Too Many Requests. Rate limit actively throttled.")
            else:
                warnings.append(f"Failed to fetch repository metadata: {err_msg}")

            return RepositoryMetadataReport(
                repository=owner_repo,
                description=None,
                default_branch="unknown",
                collected_at_utc=collected_at,
                warnings=warnings,
                sanitization_applied=True,
            )

        repo_data = repo_resp["data"]
        description = repo_data.get("description")
        default_branch = repo_data.get("default_branch", "main")

        # 2. Fetch Recent Commits
        commits_list = self._fetch_commits(owner_repo, default_branch, warnings)

        # 3. Fetch Issues & Pull Requests
        issues_list = self._fetch_issues(owner_repo, warnings)

        # 4. Fetch Actions Workflow Runs
        workflows_list = self._fetch_workflows(owner_repo, warnings)

        # Build raw report
        raw_report = RepositoryMetadataReport(
            repository=owner_repo,
            description=description,
            default_branch=default_branch,
            collected_at_utc=collected_at,
            recent_commits=[asdict(c) for c in commits_list],
            open_issues=[asdict(i) for i in issues_list],
            recent_workflows=[asdict(w) for w in workflows_list],
            warnings=warnings,
            sanitization_applied=False,
        )

        # 5. Sanitize the entire report data structure before returning
        sanitized_dict = sanitize_dict_or_list(raw_report.to_dict())
        sanitized_dict["sanitization_applied"] = True

        return RepositoryMetadataReport(
            repository=sanitized_dict["repository"],
            description=sanitized_dict["description"],
            default_branch=sanitized_dict["default_branch"],
            collected_at_utc=sanitized_dict["collected_at_utc"],
            recent_commits=sanitized_dict["recent_commits"],
            open_issues=sanitized_dict["open_issues"],
            recent_workflows=sanitized_dict["recent_workflows"],
            warnings=sanitized_dict["warnings"],
            sanitization_applied=True,
        )

    def _fetch_commits(self, owner_repo: str, branch: str, warnings: List[str]) -> List[CommitSummary]:
        resp = self._execute_api_get(f"repos/{owner_repo}/commits", {"sha": branch, "per_page": self.max_commits})
        if resp.get("error"):
            warnings.append(f"Could not fetch commits: {resp['error']}")
            return []

        commits = []
        for item in resp.get("data", []):
            commit_info = item.get("commit", {})
            sha = item.get("sha", "")[:7]
            message = commit_info.get("message", "").strip()
            # Extract first line of commit message for concise summary
            first_line = message.split("\n")[0] if message else ""
            author_info = commit_info.get("author", {})
            author_name = author_info.get("name", "Unknown")
            timestamp = author_info.get("date", "")

            commits.append(
                CommitSummary(
                    sha=sha,
                    message=truncate_text(first_line, 200),
                    author=author_name,
                    timestamp=timestamp,
                )
            )
        return commits

    def _fetch_issues(self, owner_repo: str, warnings: List[str]) -> List[IssueSummary]:
        resp = self._execute_api_get(f"repos/{owner_repo}/issues", {"state": "open", "per_page": self.max_issues})
        if resp.get("error"):
            warnings.append(f"Could not fetch issues: {resp['error']}")
            return []

        issues = []
        for item in resp.get("data", []):
            is_pr = "pull_request" in item
            labels = [l.get("name", "") for l in item.get("labels", []) if isinstance(l, dict)]
            body = item.get("body") or ""
            # Truncate body excerpt for data minimization
            body_excerpt = truncate_text(body, 300)

            issues.append(
                IssueSummary(
                    number=item.get("number", 0),
                    title=truncate_text(item.get("title", ""), 150),
                    state=item.get("state", "open"),
                    created_at=item.get("created_at", ""),
                    updated_at=item.get("updated_at", ""),
                    is_pull_request=is_pr,
                    labels=labels,
                    body_excerpt=body_excerpt,
                )
            )
        return issues

    def _fetch_workflows(self, owner_repo: str, warnings: List[str]) -> List[WorkflowRunSummary]:
        resp = self._execute_api_get(f"repos/{owner_repo}/actions/runs", {"per_page": self.max_workflow_runs})
        if resp.get("error"):
            # Actions might not be enabled or 404 for repos without workflows
            status = resp.get("status")
            if status == 404:
                return []
            warnings.append(f"Could not fetch workflow runs: {resp['error']}")
            return []

        runs = []
        runs_data = resp.get("data", {}).get("workflow_runs", [])
        for run in runs_data:
            conclusion = run.get("conclusion")
            failure_summary = None
            if conclusion == "failure":
                # Create a concise, minimized failure notification indicator
                failure_summary = f"Workflow '{run.get('name')}' failed on branch '{run.get('head_branch')}' (commit {run.get('head_sha', '')[:7]})."

            runs.append(
                WorkflowRunSummary(
                    id=run.get("id", 0),
                    name=run.get("name", "Unnamed Workflow"),
                    status=run.get("status", "unknown"),
                    conclusion=conclusion,
                    event=run.get("event", "unknown"),
                    branch=run.get("head_branch", "unknown"),
                    commit_sha=run.get("head_sha", "")[:7],
                    created_at=run.get("created_at", ""),
                    updated_at=run.get("updated_at", ""),
                    failure_summary=failure_summary,
                )
            )
        return runs
