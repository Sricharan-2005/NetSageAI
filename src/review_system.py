"""
NetSage AI - Human Review System & Responsible AI Metrics
Manages the human-in-the-loop review workflow (Accepted, Edited, Rejected),
persists reviewer feedback, and computes AI-Human agreement statistics.
"""

import os
import csv
import json
from datetime import datetime
from typing import Dict, List, Any, Optional

class HumanReviewSystem:
    def __init__(self, reviews_csv_path: Optional[str] = None):
        if reviews_csv_path is None:
            reviews_csv_path = os.path.join(os.path.dirname(__file__), "..", "data", "reviews.csv")
        self.reviews_csv_path = reviews_csv_path
        self._init_storage()

    def _init_storage(self):
        os.makedirs(os.path.dirname(self.reviews_csv_path), exist_ok=True)
        if not os.path.exists(self.reviews_csv_path):
            with open(self.reviews_csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "review_id",
                    "case_id",
                    "reviewer_name",
                    "verdict",          # Accepted, Edited, Rejected
                    "original_root_cause",
                    "corrected_root_cause",
                    "original_fix",
                    "corrected_fix",
                    "correction_rationale",
                    "responsible_ai_flag",
                    "reviewed_at"
                ])

    def get_all_reviews(self) -> List[Dict[str, Any]]:
        reviews = []
        if os.path.exists(self.reviews_csv_path):
            with open(self.reviews_csv_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    reviews.append(dict(row))
        return reviews

    def save_review(self, case_id: str, reviewer_name: str, verdict: str,
                    original_root_cause: str, corrected_root_cause: str,
                    original_fix: str, corrected_fix: str,
                    correction_rationale: str, responsible_ai_flag: bool = False) -> Dict[str, Any]:
        """
        Records or updates a human review for a given case.
        """
        all_reviews = self.get_all_reviews()
        # Remove existing review for same case_id if present
        all_reviews = [r for r in all_reviews if r.get("case_id") != case_id]

        review_id = f"REV-{case_id}-{int(datetime.now().timestamp())}"
        new_entry = {
            "review_id": review_id,
            "case_id": case_id,
            "reviewer_name": reviewer_name,
            "verdict": verdict,
            "original_root_cause": original_root_cause,
            "corrected_root_cause": corrected_root_cause if verdict in ["Edited", "Rejected"] else original_root_cause,
            "original_fix": original_fix,
            "corrected_fix": corrected_fix if verdict in ["Edited", "Rejected"] else original_fix,
            "correction_rationale": correction_rationale,
            "responsible_ai_flag": "True" if responsible_ai_flag or verdict in ["Edited", "Rejected"] else "False",
            "reviewed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        all_reviews.append(new_entry)

        with open(self.reviews_csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=[
                "review_id", "case_id", "reviewer_name", "verdict",
                "original_root_cause", "corrected_root_cause",
                "original_fix", "corrected_fix", "correction_rationale",
                "responsible_ai_flag", "reviewed_at"
            ])
            writer.writeheader()
            writer.writerows(all_reviews)

        return new_entry

    def compute_agreement_metrics(self, total_cases: int = 32) -> Dict[str, Any]:
        reviews = self.get_all_reviews()
        reviewed_count = len(reviews)
        
        accepted_count = sum(1 for r in reviews if r.get("verdict") == "Accepted")
        edited_count = sum(1 for r in reviews if r.get("verdict") == "Edited")
        rejected_count = sum(1 for r in reviews if r.get("verdict") == "Rejected")
        pending_count = max(0, total_cases - reviewed_count)

        agreement_rate = (accepted_count / reviewed_count * 100) if reviewed_count > 0 else 0.0
        correction_rate = ((edited_count + rejected_count) / reviewed_count * 100) if reviewed_count > 0 else 0.0

        return {
            "total_cases": total_cases,
            "reviewed_count": reviewed_count,
            "pending_count": pending_count,
            "accepted_count": accepted_count,
            "edited_count": edited_count,
            "rejected_count": rejected_count,
            "agreement_rate": round(agreement_rate, 1),
            "correction_rate": round(correction_rate, 1),
            "responsible_ai_corrected_count": edited_count + rejected_count
        }
