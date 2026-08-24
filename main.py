"""
MediaVault — a personal offline archive of every movie, show, game, and book
you've finished, turned into a collectible card game based on your own life.

Run locally with:  flet run main.py
Package as a desktop app with: flet pack main.py  (see README.md)
"""

import os
import shutil
import flet as ft

import db
import metadata

RARITY_COLORS = {
    "Common": "#9E9E9E",
    "Uncommon": "#4CAF50",
    "Rare": "#2196F3",
    "Epic": "#9C27B0",
    "Mythic": "#E91E63",
    "Legendary": "#FFB300",
}

MEDIA_ICONS = {
    "movie": ft.Icons.MOVIE,
    "tv": ft.Icons.TV,
    "game": ft.Icons.SPORTS_ESPORTS,
    "book": ft.Icons.MENU_BOOK,
    "album": ft.Icons.ALBUM,
}

MEDIA_TYPES = ["movie", "tv", "game", "book", "album"]


def main(page: ft.Page):
    page.title = "MediaVault"
    page.window.width = 1200
    page.window.height = 800
    page.window.min_width = 900
    page.window.min_height = 600
    page.bgcolor = "#0F1115"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0

    db.init_db()

    content_area = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO)

    # ---------- shared helpers ----------

    def build_card(item, on_click=None):
        rarity = item["rarity"]
        color = RARITY_COLORS.get(rarity, "#9E9E9E")
        cover = item.get("cover_path")
        cover_widget = (
            ft.Image(src=cover, width=160, height=220, fit=ft.ImageFit.COVER,
                      border_radius=8)
            if cover and os.path.exists(cover)
            else ft.Container(
                width=160, height=220, bgcolor="#1C1F26", border_radius=8,
                alignment=ft.Alignment(0, 0),
                content=ft.Icon(MEDIA_ICONS.get(item["media_type"], ft.Icons.STAR),
                                 size=48, color=color),
            )
        )
        card = ft.Container(
            width=180,
            border_radius=14,
            padding=10,
            bgcolor="#1A1D24",
            border=ft.border.all(2, color),
            content=ft.Column(
                spacing=6,
                controls=[
                    cover_widget,
                    ft.Text(item["title"], weight=ft.FontWeight.BOLD, size=13,
                             max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                    ft.Row([
                        ft.Container(
                            padding=ft.padding.symmetric(4, 8),
                            bgcolor=color, border_radius=20,
                            content=ft.Text(rarity, size=10, color="#FFFFFF",
                                             weight=ft.FontWeight.BOLD),
                        ),
                        ft.Text(f"{item['rating']}/10", size=12, color="#AAAAAA"),
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ft.Text(f"{item.get('year') or ''}", size=11, color="#888888"),
                ],
            ),
        )
        if on_click:
            return ft.GestureDetector(content=card, on_tap=lambda e: on_click(item))
        return card

    def cards_grid(items, on_click=None):
        return ft.Row(wrap=True, spacing=16, run_spacing=16,
                       controls=[build_card(i, on_click) for i in items])

    def show_item_detail(item):
        rarity = item["rarity"]
        color = RARITY_COLORS.get(rarity, "#9E9E9E")

        def do_delete(e):
            db.delete_item(item["id"])
            page.close(dlg)
            go_dashboard(None)

        dlg = ft.AlertDialog(
            title=ft.Text(item["title"]),
            content=ft.Column(
                width=420, tight=True, spacing=8,
                controls=[
                    ft.Row([
                        ft.Container(padding=ft.padding.symmetric(4, 10),
                                     bgcolor=color, border_radius=20,
                                     content=ft.Text(rarity, color="#fff",
                                                      weight=ft.FontWeight.BOLD)),
                        ft.Text(f"{item['rating']}/10", size=16),
                    ]),
                    ft.Text(f"Type: {item['media_type'].title()}"),
                    ft.Text(f"Creator: {item.get('creator') or '—'}"),
                    ft.Text(f"Cast/Crew: {item.get('cast_or_crew') or '—'}"),
                    ft.Text(f"Genre: {item.get('genre') or '—'}"),
                    ft.Text(f"Platform: {item.get('platform') or '—'}"),
                    ft.Text(f"Year: {item.get('year') or '—'}"),
                    ft.Text(f"Finished: {item.get('date_finished') or '—'}"),
                    ft.Divider(),
                    ft.Text(item.get("notes") or "No notes written.", italic=True),
                ],
            ),
            actions=[
                ft.TextButton("Delete", on_click=do_delete),
                ft.TextButton("Close", on_click=lambda e: page.close(dlg)),
            ],
        )
        page.open(dlg)

    # ---------- screens ----------

    def go_dashboard(e):
        stats = db.get_stats()
        items = db.get_all_items()[:12]
        content_area.controls = [
            ft.Container(
                padding=24,
                content=ft.Column(spacing=20, controls=[
                    ft.Text("Dashboard", size=26, weight=ft.FontWeight.BOLD),
                    ft.Row(spacing=16, controls=[
                        stat_box("Total Items", stats["total"]),
                        stat_box("Avg Rating", stats["avg_rating"]),
                        stat_box("Legendary", stats["legendary"]),
                        stat_box("Movies", stats["by_type"].get("movie", 0)),
                        stat_box("Games", stats["by_type"].get("game", 0)),
                        stat_box("Books", stats["by_type"].get("book", 0)),
                    ]),
                    ft.Text("Recently Added", size=18, weight=ft.FontWeight.BOLD),
                    cards_grid(items, on_click=show_item_detail)
                    if items else ft.Text("Nothing archived yet — add your first item!",
                                            color="#888888"),
                ]),
            )
        ]
        page.update()

    def stat_box(label, value):
        return ft.Container(
            width=150, height=90, bgcolor="#1A1D24", border_radius=12, padding=14,
            content=ft.Column(spacing=4, controls=[
                ft.Text(str(value), size=24, weight=ft.FontWeight.BOLD),
                ft.Text(label, size=12, color="#888888"),
            ]),
        )

    def go_add_item(e):
        media_type_dd = ft.Dropdown(
            label="Type", options=[ft.dropdown.Option(t) for t in MEDIA_TYPES],
            value="movie", width=200,
        )
        title_tf = ft.TextField(label="Title", width=400)
        creator_tf = ft.TextField(label="Director / Author / Studio", width=400)
        cast_tf = ft.TextField(label="Cast / Characters (comma separated)", width=400)
        genre_tf = ft.TextField(label="Genre", width=300)
        platform_tf = ft.TextField(label="Platform (Netflix, Steam, Kindle...)", width=300)
        year_tf = ft.TextField(label="Year", width=150)
        rating_dd = ft.Dropdown(
            label="Your Rating", width=150,
            options=[ft.dropdown.Option(str(i)) for i in range(1, 11)], value="7",
        )
        finished_tf = ft.TextField(label="Date Finished (YYYY-MM-DD)", width=200)
        notes_tf = ft.TextField(label="Personal notes / memory", multiline=True,
                                 min_lines=3, max_lines=6, width=620)
        cover_preview = ft.Container(width=140, height=190, bgcolor="#1C1F26",
                                      border_radius=8, alignment=ft.Alignment(0, 0),
                                      content=ft.Icon(ft.Icons.IMAGE, color="#555"))
        fetched_cover_url = {"url": ""}
        status_text = ft.Text("", color="#4CAF50")

        def do_fetch(e):
            status_text.value = "Fetching..."
            page.update()
            mtype = media_type_dd.value
            title = title_tf.value.strip()
            if not title:
                status_text.value = "Type a title first."
                page.update()
                return
            if mtype == "book":
                result = metadata.fetch_book(title)
            elif mtype in ("movie", "tv"):
                result = metadata.fetch_movie_or_tv(title, mtype)
            elif mtype == "game":
                result = metadata.fetch_game(title)
            else:
                result = {}

            if result.get("error"):
                status_text.value = f"Couldn't fetch: {result['error']}"
            elif not result:
                status_text.value = "No match found — enter details manually."
            else:
                if result.get("title"):
                    title_tf.value = result["title"]
                if result.get("year"):
                    year_tf.value = str(result["year"])
                if result.get("genre"):
                    genre_tf.value = result["genre"]
                if result.get("platform"):
                    platform_tf.value = result["platform"]
                if result.get("creator"):
                    creator_tf.value = result["creator"]
                if result.get("cover_url"):
                    fetched_cover_url["url"] = result["cover_url"]
                    cover_preview.content = ft.Image(
                        src=result["cover_url"], width=140, height=190,
                        fit=ft.ImageFit.COVER, border_radius=8,
                    )
                status_text.value = "Details fetched. Review and save."
            page.update()

        def do_save(e):
            if not title_tf.value.strip():
                status_text.value = "Title is required."
                page.update()
                return
            item_data = {
                "media_type": media_type_dd.value,
                "title": title_tf.value.strip(),
                "creator": creator_tf.value.strip(),
                "cast_or_crew": cast_tf.value.strip(),
                "genre": genre_tf.value.strip(),
                "platform": platform_tf.value.strip(),
                "year": int(year_tf.value) if year_tf.value.strip().isdigit() else None,
                "rating": int(rating_dd.value),
                "notes": notes_tf.value.strip(),
                "date_finished": finished_tf.value.strip(),
                "cover_path": "",
            }
            new_id = db.add_item(item_data)

            if fetched_cover_url["url"]:
                save_path = os.path.join(db.COVERS_DIR, f"{new_id}.jpg")
                if metadata.download_cover(fetched_cover_url["url"], save_path):
                    db.update_item(new_id, {"cover_path": save_path})

            status_text.value = "Saved! Added to your archive."
            page.update()
            go_dashboard(None)

        content_area.controls = [
            ft.Container(padding=24, content=ft.Column(spacing=14, controls=[
                ft.Text("Add New Item", size=26, weight=ft.FontWeight.BOLD),
                ft.Row([media_type_dd, rating_dd, year_tf]),
                title_tf,
                ft.Row([creator_tf]),
                cast_tf,
                ft.Row([genre_tf, platform_tf]),
                finished_tf,
                notes_tf,
                ft.Row([
                    cover_preview,
                    ft.Column([
                        ft.ElevatedButton("Fetch details online", icon=ft.Icons.CLOUD_DOWNLOAD,
                                           on_click=do_fetch),
                        ft.Text("Optional — needs internet. Leave blank fields to\n"
                                "enter everything manually instead.",
                                size=11, color="#888888"),
                    ]),
                ]),
                status_text,
                ft.ElevatedButton("Save to Archive", icon=ft.Icons.SAVE, on_click=do_save,
                                   bgcolor="#2196F3", color="#fff"),
            ]))
        ]
        page.update()

    def go_timeline(e):
        items = db.get_all_items(order_by="date_finished DESC")
        rows = []
        for item in items:
            color = RARITY_COLORS.get(item["rarity"], "#9E9E9E")
            rows.append(
                ft.Row(spacing=14, controls=[
                    ft.Container(width=10, height=10, bgcolor=color, border_radius=10),
                    ft.Text(item.get("date_finished") or "—", width=100, color="#888888"),
                    ft.Icon(MEDIA_ICONS.get(item["media_type"], ft.Icons.STAR), size=16),
                    ft.Text(item["title"], weight=ft.FontWeight.BOLD, expand=True),
                    ft.Text(f"{item['rating']}/10", color=color),
                ])
            )
        body = rows if rows else [ft.Text("Nothing to show yet.", color="#888888")]
        content_area.controls = [
            ft.Container(padding=24, content=ft.Column(spacing=16, controls=[
                ft.Text("Timeline", size=26, weight=ft.FontWeight.BOLD),
                *body,
            ]))
        ]
        page.update()

    def go_hall_of_fame(e):
        items = [i for i in db.get_all_items(order_by="rating DESC") if i["rating"] >= 9]
        content_area.controls = [
            ft.Container(padding=24, content=ft.Column(spacing=16, controls=[
                ft.Text("🏆 Hall of Fame", size=26, weight=ft.FontWeight.BOLD),
                ft.Text("Your Mythic (9) and Legendary (10) rated items.", color="#888888"),
                cards_grid(items, on_click=show_item_detail)
                if items else ft.Text("Nothing here yet — rate something a 9 or 10!",
                                        color="#888888"),
            ]))
        ]
        page.update()

    def go_search(e):
        query_tf = ft.TextField(label="Search title, creator, cast, genre, platform...",
                                 width=400)
        type_dd = ft.Dropdown(label="Type", width=150,
                               options=[ft.dropdown.Option("All")] +
                                       [ft.dropdown.Option(t) for t in MEDIA_TYPES],
                               value="All")
        min_rating_dd = ft.Dropdown(label="Min rating", width=130,
                                     options=[ft.dropdown.Option(str(i)) for i in range(1, 11)],
                                     value="1")
        results_area = ft.Column()

        def do_search(e):
            items = db.search_items(
                query=query_tf.value.strip(),
                media_type=type_dd.value,
                min_rating=int(min_rating_dd.value),
            )
            results_area.controls = [cards_grid(items, on_click=show_item_detail)] \
                if items else [ft.Text("No matches.", color="#888888")]
            page.update()

        content_area.controls = [
            ft.Container(padding=24, content=ft.Column(spacing=16, controls=[
                ft.Text("Smart Search", size=26, weight=ft.FontWeight.BOLD),
                ft.Row([query_tf, type_dd, min_rating_dd,
                        ft.ElevatedButton("Search", on_click=do_search)]),
                results_area,
            ]))
        ]
        page.update()

    # ---------- navigation ----------

    rail = ft.NavigationRail(
        selected_index=0,
        label_type=ft.NavigationRailLabelType.ALL,
        bgcolor="#14161B",
        destinations=[
            ft.NavigationRailDestination(icon=ft.Icons.DASHBOARD, label="Dashboard"),
            ft.NavigationRailDestination(icon=ft.Icons.ADD_BOX, label="Add Item"),
            ft.NavigationRailDestination(icon=ft.Icons.TIMELINE, label="Timeline"),
            ft.NavigationRailDestination(icon=ft.Icons.EMOJI_EVENTS, label="Hall of Fame"),
            ft.NavigationRailDestination(icon=ft.Icons.SEARCH, label="Search"),
        ],
        on_change=lambda e: [go_dashboard, go_add_item, go_timeline,
                              go_hall_of_fame, go_search][e.control.selected_index](e),
    )

    page.add(
        ft.Row(expand=True, spacing=0, controls=[
            rail,
            ft.VerticalDivider(width=1),
            content_area,
        ])
    )

    go_dashboard(None)


if __name__ == "__main__":
    ft.app(target=main)
