import logging
import httpx
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from urllib.parse import urlparse
from app.config import settings

logger = logging.getLogger(__name__)

class GitHubService:
    """
    Clean integration service for fetching repository telemetry from GitHub API.
    Handles unauthenticated and token-authenticated requests, parses commit history,
    pull requests, issues, and contributor breakdown.
    """
    
    def __init__(self, token: Optional[str] = None):
        self.token = token or settings.GITHUB_TOKEN

    def parse_repo_owner_and_name(self, repo_url: str) -> Optional[tuple[str, str]]:
        if not repo_url:
            return None
        try:
            parsed = urlparse(repo_url)
            parts = [p for p in parsed.path.strip("/").split("/") if p]
            if len(parts) >= 2:
                owner = parts[0]
                repo = parts[1].replace(".git", "")
                return owner, repo
        except Exception as e:
            logger.warning(f"Error parsing GitHub URL {repo_url}: {e}")
        return None

    async def fetch_repository_activity(self, repo_url: str) -> Dict[str, Any]:
        """
        Retrieves real live repository telemetry from GitHub REST API.
        If no connection or repo not found, returns a structured status object.
        """
        parsed = self.parse_repo_owner_and_name(repo_url)
        if not parsed:
            return {
                "connected": False,
                "error": "Invalid or missing GitHub repository URL",
                "repo_url": repo_url,
                "commit_count": 0,
                "pull_requests_count": 0,
                "open_issues_count": 0,
                "days_since_last_commit": 999,
                "recent_commits": [],
                "contributors": {}
            }

        owner, repo = parsed
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "ProjectPulse-Academic-Monitoring/1.0"
        }
        if self.token:
            headers["Authorization"] = f"token {self.token}"

        base_url = f"https://api.github.com/repos/{owner}/{repo}"

        try:
            async with httpx.AsyncClient(timeout=6.0) as client:
                # 1. Fetch repo metadata
                repo_resp = await client.get(base_url, headers=headers)
                if repo_resp.status_code == 404:
                    return {
                        "connected": False,
                        "error": "Repository not found or private without authentication token",
                        "repo_url": repo_url,
                        "owner": owner,
                        "repo": repo,
                        "commit_count": 0,
                        "days_since_last_commit": 999
                    }
                elif repo_resp.status_code != 200:
                    return {
                        "connected": False,
                        "error": f"GitHub API returned HTTP {repo_resp.status_code}",
                        "repo_url": repo_url,
                        "commit_count": 0,
                        "days_since_last_commit": 999
                    }

                repo_info = repo_resp.json()

                # 2. Fetch recent commits (last 30)
                commits_resp = await client.get(f"{base_url}/commits?per_page=30", headers=headers)
                recent_commits = []
                days_since_last = 999
                commit_count = 0
                contributors_map = {}

                if commits_resp.status_code == 200:
                    commits_data = commits_resp.json()
                    commit_count = len(commits_data)
                    
                    if commits_data:
                        first_date_str = commits_data[0]["commit"]["committer"]["date"]
                        try:
                            last_commit_dt = datetime.fromisoformat(first_date_str.replace("Z", "+00:00"))
                            days_since_last = (datetime.now(timezone.utc) - last_commit_dt).days
                        except Exception:
                            days_since_last = 0

                    for c in commits_data[:10]:
                        author_name = c.get("commit", {}).get("author", {}).get("name", "Unknown")
                        author_login = c.get("author", {}).get("login", author_name) if c.get("author") else author_name
                        msg = c.get("commit", {}).get("message", "").split("\n")[0]
                        date_str = c.get("commit", {}).get("committer", {}).get("date", "")
                        sha = c.get("sha", "")[:7]
                        
                        recent_commits.append({
                            "sha": sha,
                            "message": msg,
                            "author": author_login,
                            "date": date_str
                        })
                        
                        if author_login not in contributors_map:
                            contributors_map[author_login] = {
                                "commits": 0,
                                "prs": 0,
                                "issues": 0,
                                "last_commit_days_ago": 0
                            }
                        contributors_map[author_login]["commits"] += 1

                # 3. Fetch PRs
                prs_resp = await client.get(f"{base_url}/pulls?state=all&per_page=15", headers=headers)
                pull_requests_count = len(prs_resp.json()) if prs_resp.status_code == 200 else 0

                # 4. Fetch Issues
                issues_count = repo_info.get("open_issues_count", 0)

                return {
                    "connected": True,
                    "repo_url": repo_url,
                    "owner": owner,
                    "repo": repo,
                    "default_branch": repo_info.get("default_branch", "main"),
                    "stars": repo_info.get("stargazers_count", 0),
                    "commit_count": commit_count,
                    "pull_requests_count": pull_requests_count,
                    "open_issues_count": issues_count,
                    "days_since_last_commit": max(0, days_since_last),
                    "recent_commits": recent_commits,
                    "contributors": contributors_map,
                    "last_synced_at": datetime.now(timezone.utc).isoformat()
                }

        except Exception as ex:
            logger.warning(f"GitHub API connection exception for {repo_url}: {ex}")
            return {
                "connected": False,
                "error": f"Connection to GitHub failed: {str(ex)}",
                "repo_url": repo_url,
                "commit_count": 0,
                "pull_requests_count": 0,
                "open_issues_count": 0,
                "days_since_last_commit": 999,
                "recent_commits": [],
                "contributors": {}
            }

github_service = GitHubService()
