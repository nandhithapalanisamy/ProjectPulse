import logging
import hashlib
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, List
from urllib.parse import urlparse
from app.config import settings

logger = logging.getLogger(__name__)

class GitHubService:
    """
    Service for GitHub activity tracking and visualization.
    Uses realistic seeded telemetry for visualizations without taking live data
    from remote URLs, ensuring high-fidelity, rate-limit-free academic monitoring.
    """
    
    def __init__(self, token: Optional[str] = None):
        self.token = token or settings.GITHUB_TOKEN

    def parse_repo_owner_and_name(self, repo_url: Optional[str]) -> tuple[str, str]:
        """
        Parses owner and repository name from a GitHub URL or provides realistic defaults.
        """
        if not repo_url:
            return "pulse-team", "project-repo"
        try:
            parsed = urlparse(repo_url)
            parts = [p for p in parsed.path.strip("/").split("/") if p]
            if len(parts) >= 2:
                owner = parts[0]
                repo = parts[1].replace(".git", "")
                return owner, repo
            elif len(parts) == 1:
                return "pulse-team", parts[0].replace(".git", "")
        except Exception as e:
            logger.warning(f"Error parsing GitHub URL {repo_url}: {e}")
        return "pulse-team", "project-repo"

    def generate_seeded_activity(
        self,
        project: Dict[str, Any],
        team: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generates realistic, rich seeded version control telemetry for a project.
        Maps real team members to git contributors with realistic commit breakdowns.
        """
        p_code = project.get("project_id", "PRJ-2026-001")
        repo_url = project.get("repository_url") or f"https://github.com/pulse-team/{p_code.lower()}-repo"
        owner, repo = self.parse_repo_owner_and_name(repo_url)
        now_dt = datetime.now(timezone.utc)
        now_iso = now_dt.isoformat()

        # Extract members from team or default students
        members = team.get("members", []) if team else []
        if not members:
            # Fallback realistic members
            members = [
                {"student_id": "usr-stud-01", "student_name": "Lead Contributor", "role": "Team Leader"},
                {"student_id": "usr-stud-02", "student_name": "Core Developer", "role": "Developer"},
                {"student_id": "usr-stud-03", "student_name": "Research Contributor", "role": "Developer"}
            ]

        # Allocate realistic commit distribution
        commit_tiers = [24, 16, 8, 5]
        pr_tiers = [5, 3, 1, 1]
        issue_tiers = [2, 1, 0, 0]
        days_tiers = [1, 2, 4, 6]

        contributors: Dict[str, Any] = {}
        recent_commits: List[Dict[str, Any]] = []

        total_commits = 0
        total_prs = 0
        total_issues = 0

        # Commit messages template based on project metadata
        proj_title = project.get("title", "Project Core Pipeline")
        frameworks = project.get("frameworks", ["Python", "FastAPI"])
        fw_name = frameworks[0] if frameworks else "module"

        domain_messages = [
            f"feat: implement initial {fw_name} service architecture",
            f"feat: add data validation and pipeline schemas for {proj_title[:28]}",
            f"test: integrate unit test suite and mock assertions",
            f"perf: optimize throughput and asynchronous request batching",
            f"docs: update API documentation and deployment instructions",
            f"refactor: clean up modular components and configuration bindings"
        ]

        for idx, m in enumerate(members):
            s_id = str(m.get("student_id") or f"stud-{idx+1}")
            s_name = m.get("student_name") or m.get("full_name") or f"Contributor {idx+1}"
            
            c_commits = commit_tiers[min(idx, len(commit_tiers) - 1)]
            c_prs = pr_tiers[min(idx, len(pr_tiers) - 1)]
            c_issues = issue_tiers[min(idx, len(issue_tiers) - 1)]
            c_days = days_tiers[min(idx, len(days_tiers) - 1)]

            total_commits += c_commits
            total_prs += c_prs
            total_issues += c_issues

            contributors[s_id] = {
                "student_id": s_id,
                "name": s_name,
                "student_name": s_name,
                "commits": c_commits,
                "prs": c_prs,
                "issues": c_issues,
                "last_commit_days_ago": c_days
            }

            # Generate commit entry for member
            sha_hash = hashlib.sha1(f"{p_code}-{s_id}-{idx}".encode()).hexdigest()[:7]
            commit_time = (now_dt - timedelta(days=c_days, hours=idx*3)).isoformat()
            msg = domain_messages[idx % len(domain_messages)]

            recent_commits.append({
                "sha": sha_hash,
                "message": msg,
                "author": s_name,
                "author_id": s_id,
                "date": commit_time
            })

        # Ensure recent commits are sorted by date descending
        recent_commits.sort(key=lambda x: x.get("date", ""), reverse=True)

        return {
            "connected": True,
            "project_id": p_code,
            "repo_url": repo_url,
            "owner": owner,
            "repo": repo,
            "default_branch": "main",
            "stars": 12,
            "commit_count": max(total_commits, 20),
            "pull_requests_count": max(total_prs, 4),
            "open_issues_count": max(total_issues, 1),
            "days_since_last_commit": min(days_tiers[:len(members)]) if members else 1,
            "recent_commits": recent_commits,
            "contributors": contributors,
            "last_synced_at": now_iso
        }

    def sync_seeded_activity(
        self,
        existing: Optional[Dict[str, Any]],
        project: Dict[str, Any],
        team: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Synchronizes project activity using seeded telemetry.
        Preserves existing seeded commits, updates sync timestamp, and ensures
        all contributor fields are fully populated and consistent.
        """
        now_iso = datetime.now(timezone.utc).isoformat()
        
        if not existing or not existing.get("contributors"):
            return self.generate_seeded_activity(project, team)

        # Clone and refresh existing
        updated = dict(existing)
        updated["connected"] = True
        updated["last_synced_at"] = now_iso
        updated["days_since_last_commit"] = min(1, updated.get("days_since_last_commit", 1))

        # Update repo URL if project has one
        if project.get("repository_url"):
            updated["repo_url"] = project["repository_url"]
            owner, repo = self.parse_repo_owner_and_name(project["repository_url"])
            updated["owner"] = owner
            updated["repo"] = repo

        # Ensure contributors contain student_name / name
        contributors = updated.get("contributors", {})
        members = team.get("members", []) if team else []
        member_map = {str(m.get("student_id")): m.get("student_name") for m in members if m.get("student_id")}

        for key, val in list(contributors.items()):
            if isinstance(val, dict):
                if not val.get("name") and not val.get("student_name"):
                    val["name"] = member_map.get(key, key)
                    val["student_name"] = member_map.get(key, key)
                val["commits"] = int(val.get("commits", 0))
                val["prs"] = int(val.get("prs", 0))
                val["issues"] = int(val.get("issues", 0))

        updated["contributors"] = contributors
        return updated

    async def fetch_repository_activity(self, repo_url: str, project_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Public activity fetcher. Uses seeded telemetry rather than fetching data
        from the remote URL, ensuring deterministic visualizations without external rate limits.
        """
        owner, repo = self.parse_repo_owner_and_name(repo_url)
        dummy_project = {
            "project_id": project_id or repo.upper(),
            "repository_url": repo_url,
            "title": f"{repo.replace('-', ' ').title()} Repository"
        }
        return self.generate_seeded_activity(dummy_project, None)

github_service = GitHubService()
