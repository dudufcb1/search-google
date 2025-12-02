import json
from datetime import datetime, date
from pathlib import Path
from typing import Optional
import threading


class AccountRotator:
    def __init__(self, config_path: str = "config/accounts.json"):
        self.config_path = Path(config_path)
        self.lock = threading.Lock()
        self._load_config()

    def _load_config(self) -> None:
        with open(self.config_path, "r") as f:
            self.config = json.load(f)
        self.max_requests = self.config["max_requests_per_day"]
        self.accounts = self.config["accounts"]

    def _save_config(self) -> None:
        with open(self.config_path, "w") as f:
            json.dump(self.config, f, indent=2)

    def _reset_if_new_day(self, account: dict) -> bool:
        today = date.today().isoformat()
        if account["last_reset"] != today:
            account["requests_today"] = 0
            account["last_reset"] = today
            return True
        return False

    def get_available_account(self) -> Optional[dict]:
        with self.lock:
            for account in self.accounts:
                self._reset_if_new_day(account)
                if account["requests_today"] < self.max_requests:
                    return account
            return None

    def increment_usage(self, account_name: str) -> int:
        with self.lock:
            for account in self.accounts:
                if account["name"] == account_name:
                    self._reset_if_new_day(account)
                    account["requests_today"] += 1
                    self._save_config()
                    return self.max_requests - account["requests_today"]
            return 0

    def get_all_status(self) -> list[dict]:
        with self.lock:
            status = []
            for account in self.accounts:
                self._reset_if_new_day(account)
                remaining = self.max_requests - account["requests_today"]
                status.append({
                    "name": account["name"],
                    "requests_today": account["requests_today"],
                    "requests_remaining": remaining,
                    "available": remaining > 0
                })
            self._save_config()
            return status

    def get_total_remaining(self) -> int:
        with self.lock:
            total = 0
            for account in self.accounts:
                self._reset_if_new_day(account)
                total += self.max_requests - account["requests_today"]
            return total
