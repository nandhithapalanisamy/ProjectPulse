from datetime import datetime, timezone
from typing import List, Dict, Any
from app.schemas.health import (
    ContributionLevel,
    StudentContribution,
    StudentEvidence,
    ContributionAnalysisResponse
)

class StudentContributionEngine:
    """
    Multi-signal student contribution analysis engine.
    Analyzes task completion, GitHub commits/PRs, document submissions,
    and review attendance. Computes an assistive indicator (HIGH, MODERATE, LOW)
    with explicit evidence.
    """

    def analyze_team_contributions(
        self,
        project_id: str,
        team_members: List[Dict[str, Any]],
        tasks: List[Dict[str, Any]],
        submissions: List[Dict[str, Any]],
        reviews: List[Dict[str, Any]],
        git_activity: Dict[str, Any]
    ) -> ContributionAnalysisResponse:
        
        if not team_members:
            return ContributionAnalysisResponse(
                project_id=project_id,
                team_size=0,
                is_uneven_warning=False,
                students=[],
                analyzed_at=datetime.now(timezone.utc).isoformat()
            )
            
        student_results: List[StudentContribution] = []
        scores: List[float] = []
        
        git_contributors = git_activity.get("contributors", {}) if git_activity else {}
        
        for member in team_members:
            s_id = str(member.get("student_id") or member.get("id"))
            s_name = member.get("student_name") or member.get("full_name", "Student")
            s_roll = member.get("roll_number")
            s_role = member.get("role", "Developer")
            
            # 1. Tasks analysis
            member_tasks = [t for t in tasks if str(t.get("assigned_student_id")) == s_id]
            assigned_cnt = len(member_tasks)
            completed_cnt = sum(1 for t in member_tasks if t.get("status") == "COMPLETED")
            task_rate = (completed_cnt / assigned_cnt * 100.0) if assigned_cnt > 0 else 50.0
            
            # 2. GitHub signal
            # Match contributor by name or student_id if available
            git_stats = git_contributors.get(s_id) or git_contributors.get(s_name) or {}
            commits = git_stats.get("commits", 0)
            prs = git_stats.get("prs", 0)
            issues = git_stats.get("issues", 0)
            days_ago = git_stats.get("last_commit_days_ago", 5)
            
            # 3. Submissions made
            subs_made = sum(1 for s in submissions if str(s.get("submitted_by")) == s_id)
            
            # 4. Review participation
            rev_attended = 0
            rev_total = 0
            rev_score_sum = 0.0
            for r in reviews:
                for ev in r.get("student_evaluations", []):
                    if str(ev.get("student_id")) == s_id:
                        rev_total += 1
                        if ev.get("attendance", True):
                            rev_attended += 1
                        rev_score_sum += float(ev.get("marks", 0.0))
                        
            avg_rev_score = (rev_score_sum / rev_total) if rev_total > 0 else 75.0
            attended_all = (rev_attended == rev_total) if rev_total > 0 else True
            
            # Compute composite contribution score (0 - 100)
            # Weights: Tasks (35%), GitHub (25%), Submissions (20%), Review (20%)
            t_score = min(100.0, (completed_cnt * 25.0) if assigned_cnt == 0 else task_rate)
            g_score = min(100.0, (commits * 5.0) + (prs * 15.0) + (issues * 10.0))
            s_score = min(100.0, subs_made * 35.0 if subs_made > 0 else 50.0)
            r_score = avg_rev_score if rev_total > 0 else 75.0
            
            composite = (0.35 * t_score) + (0.25 * g_score) + (0.20 * s_score) + (0.20 * r_score)
            composite = round(max(0.0, min(100.0, composite)), 1)
            scores.append(composite)
            
            # Indicator classification
            if composite >= 70.0:
                indicator = ContributionLevel.HIGH
                note = "Active contributor with balanced participation across tasks and repository."
            elif composite >= 45.0:
                indicator = ContributionLevel.MODERATE
                note = "Consistent participation; recommended to increase code integration activity."
            else:
                indicator = ContributionLevel.LOW
                note = "Contribution pattern requires faculty review and mentoring."
                
            # Evidence summary points
            points = []
            if assigned_cnt > 0:
                points.append(f"{completed_cnt} of {assigned_cnt} assigned tasks completed ({task_rate:.0f}%)")
            else:
                points.append("No individual tasks explicitly assigned in current milestone")
                
            if commits > 0 or prs > 0:
                points.append(f"{commits} repository commits, {prs} pull requests recorded")
            else:
                points.append("No repository commit activity recorded under this profile")
                
            if subs_made > 0:
                points.append(f"{subs_made} project deliverable submission(s) logged")
                
            if rev_total > 0:
                points.append(f"Attended {rev_attended}/{rev_total} formal project reviews (Avg score: {avg_rev_score:.1f})")
                
            evidence = StudentEvidence(
                tasks_assigned=assigned_cnt,
                tasks_completed=completed_cnt,
                task_completion_rate=round(task_rate, 1),
                github_commits=commits,
                pull_requests=prs,
                issues_closed=issues,
                submissions_made=subs_made,
                review_attendance=attended_all,
                review_score=round(avg_rev_score, 1),
                recent_activity_days_ago=days_ago if commits > 0 else None,
                summary_points=points
            )
            
            student_results.append(StudentContribution(
                student_id=s_id,
                student_name=s_name,
                roll_number=s_roll,
                role=s_role,
                indicator=indicator,
                score=composite,
                assistive_note=note,
                evidence=evidence
            ))
            
        # Calculate percentage shares and copy evidence fields
        total_score = sum(s.score for s in student_results)
        for s in student_results:
            pct = round((s.score / total_score * 100.0), 1) if total_score > 0 else (round(100.0 / len(student_results), 1) if student_results else 0.0)
            s.contribution_percentage = pct
            s.tasks_completed = s.evidence.tasks_completed
            s.tasks_assigned = s.evidence.tasks_assigned
            s.submissions_count = s.evidence.submissions_made
            s.commits_count = s.evidence.github_commits

        # Detect uneven contribution & variance
        is_uneven = False
        warning_msg = None
        variance_score = 0.0
        if len(scores) >= 2:
            max_s = max(scores)
            min_s = min(scores)
            variance_score = round(max_s - min_s, 1)
            if (max_s - min_s) >= 40.0:
                is_uneven = True
                warning_msg = (
                    "Potentially uneven contribution detected across team members. "
                    "A score gap of 40+ points was identified. Faculty review is recommended to balance workload."
                )

        balance_status = "Uneven Workload Detected" if is_uneven else "Balanced Distribution"
        balance_explanation = warning_msg or "All team members demonstrate proportionate execution across project deliverables."

        return ContributionAnalysisResponse(
            project_id=project_id,
            team_size=len(team_members),
            is_uneven_warning=is_uneven,
            warning_message=warning_msg,
            balance_status=balance_status,
            balance_explanation=balance_explanation,
            variance_score=variance_score,
            students=student_results,
            member_contributions=student_results,
            analyzed_at=datetime.now(timezone.utc).isoformat()
        )

contribution_engine = StudentContributionEngine()
