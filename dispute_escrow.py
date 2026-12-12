# { "Depends": "py-genlayer:test" }

from genlayer import *
import json


class DisputeEscrow(gl.Contract):
    buyer: str
    seller: str
    task_description: str
    submission_url: str
    status: str
    verdict_reason: str

    def __init__(self, seller: str, task_description: str):
        self.buyer = str(gl.message.sender_address)
        self.seller = seller
        self.task_description = task_description
        self.submission_url = ""
        self.status = "OPEN"
        self.verdict_reason = ""

    @gl.public.write
    def submit_work(self, submission_url: str):
        if self.status != "OPEN":
            raise Exception("Escrow is not open for submission")
        self.submission_url = submission_url
        self.status = "PENDING_REVIEW"

    @gl.public.write
    def evaluate_submission(self):
        if self.status != "PENDING_REVIEW":
            raise Exception("No submission pending review")

        task = self.task_description
        url = self.submission_url

        def check_work():
            web_data = gl.nondet.web.render(url, mode="text")
            prompt = f"""
            You are an impartial escrow validator.
            Task requirement: {task}
            Submitted content from {url}:
            {web_data[:4000]}

            Decide if the work reasonably satisfies the task requirement.
            Respond strictly in JSON:
            {{"approved": true or false, "reason": "brief explanation"}}
            """
            result = gl.nondet.exec_prompt(prompt)
            return result.replace("```json", "").replace("```", "").strip()

        raw = gl.eq_principle.strict_eq(check_work)
        parsed = json.loads(raw)

        self.status = "APPROVED" if parsed.get("approved") else "REJECTED"
        self.verdict_reason = parsed.get("reason", "")

    @gl.public.view
    def get_status(self) -> dict:
        return {
            "buyer": self.buyer,
            "seller": self.seller,
            "status": self.status,
            "submission_url": self.submission_url,
            "verdict_reason": self.verdict_reason,
        }
