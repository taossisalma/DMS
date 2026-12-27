"""Appariement des alertes détectées avec les épisodes annotés."""


def match_alerts_detailed(alert_times, episodes, max_delay_seconds):
    if max_delay_seconds < 0:
        raise ValueError("max_delay_seconds doit être positif ou nul")

    # Process alerts chronologically and give each one to the earliest
    # episode whose [start, start + max_delay] window contains it. This
    # maximum-cardinality interval matching avoids wasting an alert on a
    # later episode when an earlier episode has no other eligible alert.
    ordered_episodes = sorted(
        (float(start), index) for index, (start, _) in enumerate(episodes)
    )
    ordered_alerts = sorted(
        (float(alert_time), index) for index, alert_time in enumerate(alert_times)
    )
    episode_cursor = 0
    matched_alerts = set()
    matched_episodes = set()
    pairs = []

    for alert_time, alert_index in ordered_alerts:
        while (
            episode_cursor < len(ordered_episodes)
            and ordered_episodes[episode_cursor][0] + max_delay_seconds < alert_time
        ):
            episode_cursor += 1
        if episode_cursor >= len(ordered_episodes):
            break
        start, original_episode_index = ordered_episodes[episode_cursor]
        if start <= alert_time <= start + max_delay_seconds:
            matched_alerts.add(alert_index)
            matched_episodes.add(original_episode_index)
            pairs.append((alert_index, original_episode_index, alert_time - start))
            episode_cursor += 1

    return pairs


def match_alerts(alert_times, episodes, max_delay_seconds):
    pairs = match_alerts_detailed(alert_times, episodes, max_delay_seconds)
    delays = [delay for _, _, delay in pairs]
    false_alerts = len(alert_times) - len(pairs)
    missed_episodes = len(episodes) - len(pairs)
    return delays, false_alerts, missed_episodes
