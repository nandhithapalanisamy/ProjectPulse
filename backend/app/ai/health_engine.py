from datetime import datetime, timezone
from typing import Dict, Any, List, Tuple
from app.config import settings
from app.schemas.health import HealthCategory, HealthScoreResponse, FactorBreakdown

class ProjectHealthEngine:
    """
    Explainable AI Health Score Engine for college projects.
    Computes an explainable score (0-100) using configurable weights and thresholds.
    Generates human-readable diagnosis and actionable recommendations.
    """
    
    def __init__(self):
        self.w_milestone = settings.WEIGHT_MILESTONE
        self.w_task = settings.WEIGHT_TASK
        self.w_timeliness = settings.WEIGHT_TIMELINESS
        self.w_review = settings.WEIGHT_REVIEW
        self.w_github = settings.WEIGHT_GITHUB
        self.w_feedback = settings.WEIGHT_FEEDBACK
        self.w_trend = settings.WEIGHT_ACTIVITY_TREND
        
        self.th_healthy = settings.THRESHOLD_HEALTHY
        self.th_needs_attention = settings.THRESHOLD_NEEDS_ATTENTION

    def calculate_health(
        self,
        project_id: str,
        milestones: List[Dict[str, Any]],
        tasks: List[Dict[str, Any]],
        submissions: List[Dict[str, Any]],
        reviews: List[Dict[str, Any]],
        git_data: Dict[str, Any],
        feedbacks: List[Dict[str, Any]]
    ) -> HealthScoreResponse:
        
        reasons_why: List[str] = []
        recommended_actions: List[str] = []
        
        # 1. Milestone Score (0-100)
        milestone_score, m_status, m_detail, m_reasons, m_actions = self._evaluate_milestones(milestones)
        reasons_why.extend(m_reasons)
        recommended_actions.extend(m_actions)
        
        # 2. Task Score (0-100)
        task_score, t_status, t_detail, t_reasons, t_actions = self._evaluate_tasks(tasks)
        reasons_why.extend(t_reasons)
        recommended_actions.extend(t_actions)
        
        # 3. Submission Timeliness Score (0-100)
        time_score, s_status, s_detail, s_reasons, s_actions = self._evaluate_timeliness(milestones, submissions)
        reasons_why.extend(s_reasons)
        recommended_actions.extend(s_actions)
        
        # 4. Review Score (0-100)
        review_score, r_status, r_detail, r_reasons, r_actions = self._evaluate_reviews(reviews)
        reasons_why.extend(r_reasons)
        recommended_actions.extend(r_actions)
        
        # 5. GitHub Activity Score (0-100)
        git_score, g_status, g_detail, g_reasons, g_actions = self._evaluate_github(git_data)
        reasons_why.extend(g_reasons)
        recommended_actions.extend(g_actions)
        
        # 6. Guide Feedback Score (0-100)
        feedback_score, f_status, f_detail, f_reasons, f_actions = self._evaluate_feedback(feedbacks)
        reasons_why.extend(f_reasons)
        recommended_actions.extend(f_actions)
        
        # 7. Recent Activity Trend Score (0-100)
        trend_score, tr_status, tr_detail, tr_reasons, tr_actions = self._evaluate_trend(tasks, git_data, submissions)
        reasons_why.extend(tr_reasons)
        recommended_actions.extend(tr_actions)
        
        # Calculate Weighted Total Score
        total_score = (
            (self.w_milestone * milestone_score) +
            (self.w_task * task_score) +
            (self.w_timeliness * time_score) +
            (self.w_review * review_score) +
            (self.w_github * git_score) +
            (self.w_feedback * feedback_score) +
            (self.w_trend * trend_score)
        )
        total_score = round(max(0.0, min(100.0, total_score)), 1)
        
        # Classify
        if total_score >= self.th_healthy:
            category = HealthCategory.HEALTHY
        elif total_score >= self.th_needs_attention:
            category = HealthCategory.NEEDS_ATTENTION
        else:
            category = HealthCategory.AT_RISK
            
        factors = {
            "milestone_completion": FactorBreakdown(
                name="Milestone Completion",
                weight=self.w_milestone,
                score=round(milestone_score, 1),
                weighted_score=round(milestone_score * self.w_milestone, 2),
                status=m_status,
                detail=m_detail
            ),
            "task_completion": FactorBreakdown(
                name="Task Completion",
                weight=self.w_task,
                score=round(task_score, 1),
                weighted_score=round(task_score * self.w_task, 2),
                status=t_status,
                detail=t_detail
            ),
            "submission_timeliness": FactorBreakdown(
                name="Submission Timeliness",
                weight=self.w_timeliness,
                score=round(time_score, 1),
                weighted_score=round(time_score * self.w_timeliness, 2),
                status=s_status,
                detail=s_detail
            ),
            "review_performance": FactorBreakdown(
                name="Review Performance",
                weight=self.w_review,
                score=round(review_score, 1),
                weighted_score=round(review_score * self.w_review, 2),
                status=r_status,
                detail=r_detail
            ),
            "github_activity": FactorBreakdown(
                name="GitHub Activity",
                weight=self.w_github,
                score=round(git_score, 1),
                weighted_score=round(git_score * self.w_github, 2),
                status=g_status,
                detail=g_detail
            ),
            "guide_feedback": FactorBreakdown(
                name="Guide Feedback",
                weight=self.w_feedback,
                score=round(feedback_score, 1),
                weighted_score=round(feedback_score * self.w_feedback, 2),
                status=f_status,
                detail=f_detail
            ),
            "activity_trend": FactorBreakdown(
                name="Activity Trend",
                weight=self.w_trend,
                score=round(trend_score, 1),
                weighted_score=round(trend_score * self.w_trend, 2),
                status=tr_status,
                detail=tr_detail
            )
        }
        
        if not reasons_why:
            reasons_why.append("Project is making steady progress across all milestone targets.")
        if not recommended_actions:
            recommended_actions.append("Maintain the current momentum and prepare for upcoming review milestone.")

        # Deduplicate while preserving order
        unique_reasons = list(dict.fromkeys(reasons_why))
        unique_actions = list(dict.fromkeys(recommended_actions))
        
        return HealthScoreResponse(
            project_id=project_id,
            score=total_score,
            overall_score=total_score,
            category=category,
            factors=factors,
            reasons_why=unique_reasons,
            risk_factors=unique_reasons,
            recommended_actions=unique_actions,
            recommendations=unique_actions,
            last_calculated_at=datetime.now(timezone.utc).isoformat()
        )

    def _evaluate_milestones(self, milestones: List[Dict[str, Any]]) -> Tuple[float, str, str, List[str], List[str]]:
        if not milestones:
            return 50.0, "NEEDS_IMPROVEMENT", "No milestones registered yet", ["No project milestones have been created yet"], ["Define project milestones and schedule deadlines"]
        
        total = len(milestones)
        approved = sum(1 for m in milestones if m.get("status") == "Approved")
        delayed = sum(1 for m in milestones if m.get("status") == "Delayed")
        in_progress = sum(1 for m in milestones if m.get("status") == "In Progress")
        
        avg_completion = sum(float(m.get("completion_percentage", 0.0)) for m in milestones) / total
        
        # Penalize for delayed milestones
        score = avg_completion - (delayed * 15.0)
        score = max(0.0, min(100.0, score))
        
        reasons = []
        actions = []
        if delayed > 0:
            reasons.append(f"{delayed} milestone{'s are' if delayed > 1 else ' is'} marked as delayed or overdue")
            actions.append("Accelerate work on delayed milestones to realign with academic calendar")
        if approved == 0 and in_progress == 0:
            reasons.append("Project milestones have not yet commenced")
            actions.append("Initiate Milestone 1 documentation and requirement analysis")
            
        status = "GOOD" if score >= 70 else ("NEEDS_IMPROVEMENT" if score >= 45 else "CRITICAL")
        detail = f"{approved}/{total} approved, {avg_completion:.0f}% average completion, {delayed} delayed"
        return score, status, detail, reasons, actions

    def _evaluate_tasks(self, tasks: List[Dict[str, Any]]) -> Tuple[float, str, str, List[str], List[str]]:
        if not tasks:
            return 60.0, "NEEDS_IMPROVEMENT", "No task breakdown configured", ["No individual tasks assigned to team members"], ["Break down current milestone into actionable tasks"]
        
        total = len(tasks)
        completed = sum(1 for t in tasks if t.get("status") == "COMPLETED")
        overdue = sum(1 for t in tasks if t.get("status") == "OVERDUE")
        
        rate = (completed / total) * 100.0
        score = rate - (overdue * 10.0)
        score = max(0.0, min(100.0, score))
        
        reasons = []
        actions = []
        if overdue > 0:
            reasons.append(f"{overdue} team task{'s are' if overdue > 1 else ' is'} overdue")
            actions.append("Reassign or clear pending overdue tasks")
        if rate < 50:
            reasons.append(f"Task completion rate is low ({rate:.0f}%)")
            actions.append("Ensure student members update task statuses regularly")
            
        status = "GOOD" if score >= 70 else ("NEEDS_IMPROVEMENT" if score >= 45 else "CRITICAL")
        detail = f"{completed}/{total} tasks completed ({rate:.0f}%), {overdue} overdue"
        return score, status, detail, reasons, actions

    def _evaluate_timeliness(self, milestones: List[Dict[str, Any]], submissions: List[Dict[str, Any]]) -> Tuple[float, str, str, List[str], List[str]]:
        reasons = []
        actions = []
        
        # Check for pending submissions on overdue milestones
        today = datetime.now().date()
        unsubmitted_overdue = 0
        for m in milestones:
            due_str = m.get("due_date", "")
            if due_str and m.get("status") != "Approved" and m.get("submission_status") != "Submitted":
                try:
                    due_d = datetime.fromisoformat(due_str.split("T")[0]).date()
                    if due_d < today:
                        unsubmitted_overdue += 1
                except Exception:
                    pass
                    
        if unsubmitted_overdue > 0:
            reasons.append(f"{unsubmitted_overdue} milestone submission{' is' if unsubmitted_overdue == 1 else 's are'} past due date")
            actions.append("Submit pending milestone deliverables immediately")
            
        if not submissions:
            base_score = 50.0 if unsubmitted_overdue > 0 else 75.0
            return base_score, "NEEDS_IMPROVEMENT", "No submissions evaluated yet", reasons, actions
            
        total_subs = len(submissions)
        late_subs = sum(1 for s in submissions if s.get("is_late", False))
        on_time = total_subs - late_subs
        
        score = (on_time / total_subs) * 100.0 - (unsubmitted_overdue * 20.0)
        score = max(0.0, min(100.0, score))
        
        if late_subs > 0:
            reasons.append(f"{late_subs} document submission{'s were' if late_subs > 1 else ' was'} submitted past deadline")
            
        status = "GOOD" if score >= 75 else ("NEEDS_IMPROVEMENT" if score >= 50 else "CRITICAL")
        detail = f"{on_time}/{total_subs} on-time submissions ({score:.0f}% timeliness)"
        return score, status, detail, reasons, actions

    def _evaluate_reviews(self, reviews: List[Dict[str, Any]]) -> Tuple[float, str, str, List[str], List[str]]:
        if not reviews:
            return 75.0, "GOOD", "No reviews scheduled yet", [], ["Prepare presentation deck for first faculty review"]
            
        completed_reviews = [r for r in reviews if r.get("status") == "Completed"]
        if not completed_reviews:
            return 80.0, "GOOD", f"{len(reviews)} review(s) scheduled", [], []
            
        marks_list = []
        for r in completed_reviews:
            marks = r.get("overall_marks")
            max_m = r.get("max_marks", 100.0) or 100.0
            if marks is not None:
                marks_list.append((float(marks) / max_m) * 100.0)
                
        if not marks_list:
            return 75.0, "GOOD", "Reviews conducted awaiting mark entry", [], []
            
        avg_review = sum(marks_list) / len(marks_list)
        reasons = []
        actions = []
        if avg_review < 60:
            reasons.append(f"Faculty review evaluation score is below department expectations ({avg_review:.1f}%)")
            actions.append("Incorporate evaluation panel critique before the subsequent review")
            
        status = "GOOD" if avg_review >= 70 else ("NEEDS_IMPROVEMENT" if avg_review >= 50 else "CRITICAL")
        detail = f"Average review evaluation: {avg_review:.1f}% across {len(marks_list)} review(s)"
        return avg_review, status, detail, reasons, actions

    def _evaluate_github(self, git_data: Dict[str, Any]) -> Tuple[float, str, str, List[str], List[str]]:
        reasons = []
        actions = []
        if not git_data or not git_data.get("connected"):
            return 65.0, "NEEDS_IMPROVEMENT", "Repository not linked or awaiting sync", ["Repository activity not yet connected"], ["Link GitHub repository in project settings"]
            
        commits = git_data.get("commit_count", 0)
        prs = git_data.get("pull_requests_count", 0)
        days_since_last = git_data.get("days_since_last_commit", 0)
        
        score = 80.0
        if days_since_last > 14:
            score -= 35.0
            reasons.append(f"Last repository commit was {days_since_last} days ago")
            actions.append("Push recent code commits to demonstrate consistent development activity")
        elif days_since_last > 7:
            score -= 15.0
            reasons.append(f"Repository has been inactive for {days_since_last} days")
            actions.append("Ensure development branches are regularly merged")
            
        if commits < 5:
            score -= 20.0
            reasons.append("Very low commit volume recorded in repository")
        elif commits > 25:
            score += 10.0
            
        if prs > 3:
            score += 10.0
            
        score = max(0.0, min(100.0, score))
        status = "GOOD" if score >= 70 else ("NEEDS_IMPROVEMENT" if score >= 45 else "CRITICAL")
        detail = f"{commits} commits, {prs} PRs, active {days_since_last} days ago"
        return score, status, detail, reasons, actions

    def _evaluate_feedback(self, feedbacks: List[Dict[str, Any]]) -> Tuple[float, str, str, List[str], List[str]]:
        if not feedbacks:
            return 75.0, "GOOD", "No guide critique warnings logged", [], []
            
        scores = []
        reasons = []
        actions = []
        for fb in feedbacks:
            rating = fb.get("score") # 0 to 100 or rating out of 5
            if rating is not None:
                scores.append(float(rating))
                
        if not scores:
            return 75.0, "GOOD", f"{len(feedbacks)} feedback entries noted", [], []
            
        avg_score = sum(scores) / len(scores)
        if avg_score < 60:
            reasons.append("Guide feedback highlights areas requiring critical attention")
            actions.append("Schedule a 1-on-1 meeting with project guide to address feedback notes")
            
        status = "GOOD" if avg_score >= 70 else ("NEEDS_IMPROVEMENT" if avg_score >= 50 else "CRITICAL")
        detail = f"Average guide feedback score: {avg_score:.1f}/100"
        return avg_score, status, detail, reasons, actions

    def _evaluate_trend(self, tasks: List[Dict[str, Any]], git_data: Dict[str, Any], submissions: List[Dict[str, Any]]) -> Tuple[float, str, str, List[str], List[str]]:
        # Trend based on recent activity velocity
        days_since_git = git_data.get("days_since_last_commit", 5) if git_data else 10
        score = 85.0
        reasons = []
        actions = []
        
        if days_since_git > 14:
            score -= 40.0
            reasons.append("Recent project activity velocity has declined sharply")
            actions.append("Resume weekly sprints and log progress updates")
        elif days_since_git > 7:
            score -= 20.0
            
        score = max(0.0, min(100.0, score))
        status = "GOOD" if score >= 70 else ("NEEDS_IMPROVEMENT" if score >= 45 else "CRITICAL")
        detail = f"Activity velocity index: {score:.0f}/100"
        return score, status, detail, reasons, actions

health_engine = ProjectHealthEngine()
