"""Every question the pipeline can ask the user. To add one: write an ask_* function and register it in PROMPT."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING

import settings

if TYPE_CHECKING:
    import datasets as ds  # Only runs for type checkers, never at runtime


def ask_dataset(datasets: dict) -> ds.DatasetSpec | None:
    """Returns the chosen DatasetSpec, or None if the user typed 'exit'."""
    while True:
        choice = input(f"Type one of {list(datasets)} or 'exit': ").strip().lower()
        if choice == 'exit':
            return None
        if choice in datasets:
            return datasets[choice]
        print(f"Whooops.. try again. Options: {', '.join(datasets)}")


def ask_sub_option(options: dict) -> str | None:
    """Returns the chosen option for the current DatasetSpec, or None if the user typed 'exit'."""
    while True:
        choice = input(f"Type one of {list(options)} or 'exit': ").strip().lower()
        if choice == 'exit':
            return None
        if choice in options:
            return choice
        print(f"Whooops.. try again. Options: {', '.join(options)}")

def ask_days() -> int:
    while True:
        try:
            days = int(input(f"How many days back?: 1-{settings.MAX_DAYS_BACK}: "))
        except ValueError:
            print("Please enter a whole number or I will craaaassh! Jk I won't. :)")
            continue
        if 1 <= days <= settings.MAX_DAYS_BACK:
            return days
        print(f"Too ambitious. Please enter a number from 1 to {settings.MAX_DAYS_BACK}. :)")


def ask_top_date() -> str:
    """Return 'YYYY-MM', or None for the current data available."""
    today = datetime.now().astimezone()
    current_month = today.month
    current_year = today.year

    while True:
        answer = input("Enter 'current' or a month 'YYYY-MM': ").strip().lower()

        if answer == "current":
            prev_month = today.replace(day=1) - timedelta(days=1)
            answer = datetime.strftime(prev_month, "%Y-%m")

        try:
            date = datetime.strptime(answer, "%Y-%m")
        except ValueError:
            print("Use a format like 2026-05, or 'current'")
            continue

        if date.year < settings.MIN_YEAR:
            print(f"Please enter a year starting from {settings.MIN_YEAR}.")
            continue
        elif date.year == current_year and date.month == current_month:
            print("Data not available yet for the current month. For the most RECENT available data type 'current'. "
                  "I know a little bit confusing, please blame the developer.")
            continue

        return date.strftime("%Y-%m")

def ask_tournaments_date() -> str:
    """Return 'YYYY-MM', or None for the current data available."""
    today = datetime.now().astimezone()
    current_month = today.month
    current_year = today.year

    while True:
        answer = input("Enter a specific month 'YYYY-MM': ").strip().lower()

        try:
            date = datetime.strptime(answer, "%Y-%m")
        except ValueError:
            print("Use a format like 2026-05")
            continue

        if date.year < settings.MIN_YEAR:
            print(f"Please enter a year starting from January 2025.")
            continue
        elif date.year == current_year and date.month == current_month:
            print("Data not available yet for the current month. For the most RECENT available data type 'current'. "
                  "I know a little bit confusing, please blame the developer.")
            continue

        return date.strftime("%Y-%m")

