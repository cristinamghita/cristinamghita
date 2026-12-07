import calendar
import json
import math
import random
import subprocess
from datetime import datetime, timezone
from html import escape
from pathlib import Path

USERNAME = "cristinamghita"
OUTPUT = Path("assets/garden")

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    createdAt
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""


def fetch_year(year, now):
    start = datetime(year, 1, 1, tzinfo=timezone.utc)
    end = min(
        datetime(year, 12, 31, 23, 59, 59, tzinfo=timezone.utc),
        now,
    )
    payload = {
        "query": QUERY,
        "variables": {
            "login": USERNAME,
            "from": start.isoformat(),
            "to": end.isoformat(),
        },
    }
    result = subprocess.run(
        ["gh", "api", "graphql", "--input", "-"],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=True,
    )
    response = json.loads(result.stdout)
    if response.get("errors"):
        raise RuntimeError(json.dumps(response["errors"]))
    user = response["data"]["user"]
    if not user:
        raise RuntimeError(f"GitHub user not found: {USERNAME}")

    months = [0] * 12
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    for week in weeks:
        for day in week["contributionDays"]:
            date = datetime.fromisoformat(day["date"])
            if date.year == year:
                months[date.month - 1] += day["contributionCount"]
    return user["createdAt"], months


def history(now):
    created, current = fetch_year(now.year, now)
    first_year = datetime.fromisoformat(
        created.replace("Z", "+00:00")
    ).year
    records = []
    for year in range(first_year, now.year + 1):
        months = current if year == now.year else fetch_year(year, now)[1]
        records.append((year, months))
    return records


def render(records, dark, now):
    bg = "#0D1717" if dark else "#F6FAF8"
    ink = "#E2F2ED" if dark else "#173E38"
    muted = "#A6C2B9" if dark else "#49685F"
    wood = "#7CADA0" if dark else "#39685B"
    leaves = (
        ["#5FAF99", "#83CFB1", "#B5E4CE"]
        if dark else
        ["#216B55", "#36866A", "#5A9F7C"]
    )
    n = len(records)
    height = max(760, 290 + n * 44)
    ground = height - 130
    top = 180
    total = sum(sum(months) for _, months in records)

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 1000 {height}" role="img" '
        f'aria-labelledby="title desc">',
        '<title id="title">Cristina’s Open-Source Roots</title>',
        '<desc id="desc">A contribution tree. Each branch is a year, '
        'oldest at the roots. Monthly foliage density represents '
        'GitHub calendar contributions, not individual commits.</desc>',
        f'<rect width="1000" height="{height}" fill="{bg}"/>',
        f'<g font-family="DejaVu Sans, Arial, sans-serif" fill="{ink}">',
    ]

    def text(x, y, value, size=15, fill=None, anchor="start"):
        svg.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" '
            f'fill="{fill or ink}" text-anchor="{anchor}">'
            f'{escape(str(value))}</text>'
        )

    def path(d, width, color=wood):
        svg.append(
            f'<path d="{d}" fill="none" stroke="{color}" '
            f'stroke-width="{width:.2f}" stroke-linecap="round" '
            f'stroke-linejoin="round"/>'
        )

    text(52, 55, "CRISTINA / OPEN-SOURCE ROOTS", 14, muted)
    text(52, 94, "Small changes. Deep roots.", 29)
    text(
        52, 123,
        "A living record of the work behind the scenes.",
        15, muted,
    )

    # Roots and trunk are structural, not contribution counts.
    for direction in (-1, 1):
        for reach in (46, 90, 138):
            path(
                f"M 500 {ground} "
                f"Q {500 + direction * reach * .35} {ground + 25} "
                f"{500 + direction * reach} {ground + 43}",
                max(2, 7 - reach / 30),
            )

    path(
        f"M 500 {ground + 6} "
        f"C 479 {ground - 110} 518 {top + 150} 500 {top - 35}",
        15,
    )
    path(
        f"M 501 {ground - 4} "
        f"C 492 {ground - 120} 523 {top + 130} 500 {top - 35}",
        3, leaves[0],
    )

    maximum = max(
        (count for _, months in records for count in months),
        default=0,
    )

    for index, (year, months) in enumerate(records):
        rng = random.Random(year)
        progress = index / max(1, n - 1)
        y = ground - 35 - progress * (ground - top - 35)
        side = -1 if index % 2 == 0 else 1
        length = 285 - 105 * progress
        end_x = 500 + side * length
        end_y = y - 58
        annual = sum(months)

        svg.append(
            f'<g><title>{year}: {annual:,} calendar contributions</title>'
        )
        path(
            f"M 500 {y:.1f} "
            f"Q {500 + side * length * .52:.1f} {y - 3:.1f} "
            f"{end_x:.1f} {end_y:.1f}",
            3 + 3 * (1 - progress),
        )

        # Twelve twigs per year; no leaves for inactive months.
        for month, count in enumerate(months):
            if not count:
                continue
            t = .18 + month / 11 * .78
            x = 500 + side * length * t
            by = y - 58 * t * t
            tx = x + side * rng.uniform(8, 20)
            ty = by - rng.uniform(20, 37)
            path(
                f"M {x:.1f} {by:.1f} Q {x:.1f} {ty:.1f} "
                f"{tx:.1f} {ty:.1f}",
                1.3,
            )
            density = math.log1p(count) / math.log1p(maximum)
            leaf_count = 3 + round(14 * density)
            svg.append(
                f'<g><title>{calendar.month_name[month + 1]} '
                f'{year}: {count:,} contributions</title>'
            )
            for _ in range(leaf_count):
                lx = tx + rng.uniform(-20, 20)
                ly = ty + rng.uniform(-23, 8)
                angle = rng.uniform(-70, 70)
                color = rng.choice(leaves)
                svg.append(
                    f'<ellipse cx="{lx:.1f}" cy="{ly:.1f}" '
                    f'rx="3.2" ry="6.8" fill="{color}" '
                    f'transform="rotate({angle:.1f} {lx:.1f} {ly:.1f})"/>'
                )
            ssvg.append(chr(60) + "/g>")

        label_x = end_x + side * 24
        anchor = "end" if side < 0 else "start"
        text(label_x, end_y + 4, year, 15, ink, anchor)
        text(label_x, end_y + 24, f"{annual:,}", 12, muted, anchor)
        svg.append(chr(60) + "/g>")

    text(
        500, ground + 81,
        f"{total:,} calendar contributions · "
        f"{records[0][0]}–{records[-1][0]}",
        17, ink, "middle",
    )
    text(
        500, ground + 106,
        f"Older at the roots · Fuller foliage means more activity · "
        f"Updated {now:%Y-%m-%d} UTC",
        12, muted, "middle",
    )
    svg.append("</g></svg>")
    return "\n".join(svg)


def main():
    now = datetime.now(timezone.utc).replace(microsecond=0)
    records = history(now)
    OUTPUT.mkdir(parents=True, exist_ok=True)

    # Fetch all history successfully before replacing either image.
    for theme in ("dark", "light"):
        image = render(records, theme == "dark", now)
        (OUTPUT / f"garden-{theme}.svg").write_text(
            image, encoding="utf-8"
        )

    print(f"Generated light/dark trees for {USERNAME}.")


if __name__ == "__main__":
    main()
