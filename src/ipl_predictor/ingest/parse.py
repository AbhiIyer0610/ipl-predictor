"""Turn one Cricsheet match (a Python dict) into flat table rows.

A match file is nested: match -> innings -> overs -> deliveries. Models want flat tables,
so each match produces:
  * one row describing the match, and
  * one row per delivery, each carrying the match id so the two tables can be joined.
"""

from __future__ import annotations

# Dismissals the bowler does NOT get credit for (used to count bowler wickets correctly).
NON_BOWLER_WICKETS = {"run out", "retired hurt", "retired out", "obstructing the field"}


def phase_for_over(over_index: int) -> str:
    """Name the phase of a T20 innings. Cricsheet counts overs from 0, so 0 is the first over."""

    if over_index < 6:
        return "powerplay"  # overs 1 to 6
    if over_index >= 16:
        return "death"  # overs 17 to 20
    return "middle"  # overs 7 to 16


def parse_match(match_id: str, doc: dict) -> tuple[dict, list[dict]]:
    """Return (match_row, delivery_rows) for one match."""

    info = doc["info"]
    outcome = info.get("outcome", {})
    toss = info.get("toss", {})
    event = info.get("event", {})
    teams = info.get("teams", [None, None])
    # The registry maps each player name to a stable id. Names can be spelled differently
    # across files, so ids are what we will later use to join players to auction records.
    people = info.get("registry", {}).get("people", {})

    match_row = {
        "match_id": match_id,
        "season": str(info.get("season", "")),
        "date": info["dates"][0],  # a match can span days, so we take the first date
        "event_name": event.get("name"),
        "stage": event.get("stage"),  # e.g. "Final", missing for league games
        "match_number": event.get("match_number"),
        "venue": info.get("venue"),
        "city": info.get("city"),
        "team1": teams[0],
        "team2": teams[1],
        "toss_winner": toss.get("winner"),
        "toss_decision": toss.get("decision"),  # "bat" or "field"
        "winner": outcome.get("winner"),  # missing for ties and no-results
        "result": outcome.get("result"),  # e.g. "no result", "tie"
        "method": outcome.get("method"),  # "D/L" when rain rules were used
        "by_runs": outcome.get("by", {}).get("runs"),
        "by_wickets": outcome.get("by", {}).get("wickets"),
        "player_of_match": ", ".join(info.get("player_of_match", [])),
    }

    delivery_rows: list[dict] = []
    for innings_number, innings in enumerate(doc.get("innings", []), start=1):
        for over in innings.get("overs", []):
            over_index = over["over"]
            # ball_in_over counts every delivery, including wides and no-balls,
            # so an over can have more than 6 of them.
            for ball_in_over, ball in enumerate(over["deliveries"], start=1):
                runs = ball["runs"]
                extras = ball.get("extras", {})
                wickets = ball.get("wickets", [])  # a list, empty on most balls
                kinds = [wick["kind"] for wick in wickets]
                delivery_rows.append(
                    {
                        "match_id": match_id,
                        "innings": innings_number,
                        "is_super_over": bool(innings.get("super_over", False)),
                        "batting_team": innings["team"],
                        "over": over_index,
                        "ball_in_over": ball_in_over,
                        "phase": phase_for_over(over_index),
                        "batter": ball["batter"],
                        "bowler": ball["bowler"],
                        "non_striker": ball["non_striker"],
                        "batter_id": people.get(ball["batter"]),
                        "bowler_id": people.get(ball["bowler"]),
                        "runs_batter": runs["batter"],
                        "runs_extras": runs["extras"],
                        "runs_total": runs["total"],
                        "is_wide": "wides" in extras,
                        "is_noball": "noballs" in extras,
                        # A legal ball counts towards the over; wides and no-balls do not.
                        "is_legal": "wides" not in extras and "noballs" not in extras,
                        "is_wicket": bool(wickets),
                        "wicket_kind": kinds[0] if kinds else None,
                        "player_out": wickets[0]["player_out"] if wickets else None,
                        "is_bowler_wicket": any(kind not in NON_BOWLER_WICKETS for kind in kinds),
                    }
                )
    return match_row, delivery_rows