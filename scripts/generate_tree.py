"""Original contribution-tree generator. Python standard library only."""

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
    bg = "#102D28" if dark else "#F4EFE5"
    ink = "#F4EFE5" if dark else "#183C32"
    muted = "#B6C9B5" if dark else "#526C59"
    wood = "#B6A282" if dark else "#715A41"
    blossom = "#D7A1A8" if dark else "#A65E70"
    leaves = (
        ["#6C9780", "#8FAE92", "#BED0A6"]
        if dark else
        ["#355D46", "#4F7960", "#729369"]
    )
    n = len(records)
    height = max(860, 310 + n * 58)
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

    # Roots and flowers are decorative; foliage density carries the data.
    for side in (-1, 1):
        for j, reach in enumerate((80, 145, 215, 290)):
            depth = 62 - j * 8
            for fraction, width in ((1, 10 - j * 1.5), (.76, 4), (.46, 1.6)):
                ex = 500 + side * reach * fraction
                ey = ground + depth * fraction
                path(
                    f"M 500 {ground - 7} "
                    f"C {500 + side * 28} {ground + 27} "
                    f"{ex - side * 37:.1f} {ey - 12:.1f} "
                    f"{ex:.1f} {ey:.1f}", width,
                )
            bx = 500 + side * reach * .7
            by = ground + depth * .8
            path(
                f"M {bx:.1f} {by:.1f} "
                f"Q {bx + side * 18:.1f} {by + 10:.1f} "
                f"{bx + side * 42:.1f} {min(ground + 66, by + 18):.1f}",
                1.4,
            )

    # A tapered, gently twisting trunk, rather than a uniform stroke.
    svg.append(
        f'<path d="M 477 {ground + 12} '
        f'C 492 {ground - 60} 478 {top + 180} 501 {top - 40} '
        f'C 498 {top + 180} 524 {ground - 70} 523 {ground + 12} '
        f'Q 500 {ground - 4} 477 {ground + 12} Z" fill="{wood}"/>'
    )
    path(
        f"M 498 {ground - 10} "
        f"C 505 {ground - 110} 489 {top + 140} 501 {top - 29}",
        1.7, bg,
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
            for leaf in range(leaf_count):
                lx = tx + rng.uniform(-22, 22)
                ly = ty + rng.uniform(-24, 8)
                angle = (-1 if leaf % 2 else 1) * rng.uniform(25, 78)
                size = rng.uniform(.65, 1.1)
                color = rng.choice(leaves)
                svg.append(
                    f'<g transform="translate({lx:.1f} {ly:.1f}) '
                    f'rotate({angle:.1f}) scale({size:.2f})">'
                    f'<path d="M 0 0 C -11 -7 -10 -20 0 -29 '
                    f'C 10 -20 11 -7 0 0 Z" fill="{color}"/>'
                    f'<path d="M 0 -2 Q -1 -14 0 -26 '
                    f'M 0 -10 L -4 -16 M 0 -16 L 4 -21" '
                    f'fill="none" stroke="{bg}" stroke-width=".7" '
                    f'opacity=".65"/>'
                )
                svg.append(chr(60) + '/g>')
            # A few rose-colored blossoms, purely ornamental.
            if month in (3, 8):
                for petal in range(5):
                    angle = petal * 2 * math.pi / 5
                    px = tx + 4 * math.cos(angle)
                    py = ty - 9 + 4 * math.sin(angle)
                    svg.append(
                        f'<circle cx="{px:.1f}" cy="{py:.1f}" '
                        f'r="3.2" fill="{blossom}"/>'
                    )
                svg.append(
                    f'<circle cx="{tx:.1f}" cy="{ty - 9:.1f}" '
                    f'r="1.8" fill="{ink}"/>'
                )
            svg.append(chr(60) + '/g>')

        label_x = end_x + side * 24
        anchor = "end" if side < 0 else "start"
        text(label_x, end_y + 4, year, 15, ink, anchor)
        text(label_x, end_y + 24, f"{annual:,}", 12, muted, anchor)
        svg.append("</g>")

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
        # Reject malformed SVG rather than publishing a broken image.
        from xml.etree import ElementTree
        image = image.replace(chr(0x200B), "")
        ElementTree.fromstring(image)
        (OUTPUT / f"garden-{theme}.svg").write_text(
            image, encoding="utf-8"
        )

    print(f"Generated light/dark trees for {USERNAME}.")


if __name__ == "__main__":
    main()
