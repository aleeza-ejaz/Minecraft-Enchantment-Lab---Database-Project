"""
Minecraft Enchantment Lab
Tkinter + MySQL.

The app talks to the MySQL database `enchantments`.  Create it first by running
    enchantments.sql               (MySQL Workbench: File > Run SQL Script,
                                    or  mysql -u root -p < enchantments.sql)
then install the driver once:   pip install mysql-connector-python

Connection settings are read from environment variables (defaults in brackets):
    ENCHANT_DB_HOST [localhost]   ENCHANT_DB_PORT [3306]   ENCHANT_DB_USER [root]
    ENCHANT_DB_PASSWORD [""]      ENCHANT_DB_NAME [enchantments]
or just edit DB_CONFIG below.

Sidebar "Account": log in or sign up. Accounts are rows of the `players` table (password stored
                   as a salted PBKDF2 hash). Builds saved while logged in belong to that account.
                   Without logging in you can still build and "save", but those builds live only in
                   memory and are gone when the app closes. Nothing is written to the database.

Tab 1 "Lab":     build name, tool, rarity -> enchantment dropdown -> table -> summary
Tab 2 "Archive": scrollable grid of enchantment cards (from the `enchantments` table)
Tab 3 "Reports": the logged-in account's own builds (name, tool, rarity, dates, enchantment count,
                 total levels) and a button to delete a build

Tables used:
    enchantments       -> read: dropdowns, Archive cards
    players            -> sign up inserts a row, log in reads it
    trial_items        -> one row per saved build: name = build name, base = tool, material,
                          category = rarity, player_id = the account that owns it
    item_enchantments  -> the build's enchantments + levels
    enchantment_costs  -> read: minimum enchanting-table cost of each enchantment (summary formulas)
    enchantment_conflicts -> read: enchantments that cannot share an item
    item_stats         -> read: durability, attack damage and enchantability per tool + material

Build summary (Lab tab) formulas:
    Enchanting table level  lowest table slot (1-30) at which the hardest enchantment can appear
    Bookshelves required    fewest bookshelves that guarantee that slot level
    Theorized attack        item damage + Sharpness  (Bow: arrow damage x Power)
    Durability              base durability x Unbreaking  (see summarize())
  Table level and bookshelves are only calculated for Common builds that an enchanting table can
  really produce; every other build is a "theoretical build" (it can only be found in a world).
"""

import hashlib
import hmac
import os
import tkinter as tk
from collections import namedtuple
from tkinter import messagebox, ttk

import mysql.connector
from changes.load_env import env
DB_CONFIG = dict(
    host=env.ENCHANT_DB_HOST,
    port=env.ENCHANT_DB_PORT,
    user=env.ENCHANT_DB_USER,
    password=env.ENCHANT_DB_PASSWORD,
    database=env.ENCHANT_DB_NAME,
    autocommit=True,
)

ALL_ITEMS = "all durable items"

# compat = the `compatibility` column split on ';' 
Ench = namedtuple("Ench", "id name type compat weight obtainable max_level edition desc treasure curse")

EXPECTED_TABLES = ("enchantments", "players", "trial_items", "item_enchantments",
                   "enchantment_costs", "enchantment_conflicts", "item_stats")
EXPECTED_VIEWS = ("vw_build_summary", "vw_enchantment_catalog", "vw_conflict_pairs")


def db_check(conn):
    """Look through the database and return a list of problems (empty list = fine)."""
    problems = []
    existing_tables = {r["TABLE_NAME"].lower() for r in _query(
        conn, "SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA = DATABASE()")}
    for name in EXPECTED_TABLES:
        if name not in existing_tables:
            problems.append(f"Missing table: {name}")

    existing_views = {r["TABLE_NAME"].lower() for r in _query(
        conn, "SELECT TABLE_NAME FROM information_schema.VIEWS WHERE TABLE_SCHEMA = DATABASE()")}
    for name in EXPECTED_VIEWS:
        if name not in existing_views:
            problems.append(f"Missing view: {name}")

    if problems:
        return problems
    if _query(conn, "SELECT COUNT(*) AS n FROM enchantments")[0]["n"] == 0:
        problems.append("The enchantments table is empty")
    return problems


def db_connect():
    """Open the MySQL connection and make sure the database has been created."""
    conn = mysql.connector.connect(**DB_CONFIG)
    problems = db_check(conn)
    if problems:
        conn.close()
        raise RuntimeError("The database is not set up correctly. Run enchantments.sql first.\n\n"
                           + "\n".join(problems))
    return conn


def _query(conn, sql, params=()):
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        cur.close()


def db_load_enchants(conn):
    rows = _query(conn, "SELECT enchantment_id, name, type, compatibility, weight, obtainable, max_lvl,"
                        " game_edition, description, treasure, curse FROM enchantments ORDER BY enchantment_id")
    return [Ench(r["enchantment_id"], r["name"], r["type"] or "",
                 tuple(c.strip().lower() for c in (r["compatibility"] or "").split(";") if c.strip()),
                 r["weight"], bool(r["obtainable"]), r["max_lvl"] or 1, r["game_edition"] or "",
                 r["description"] or "", bool(r["treasure"]), bool(r["curse"])) for r in rows]


def db_load_costs(conn):
    """{enchantment_id: (min_cost_base, min_cost_per_level)}"""
    return {r["enchantment_id"]: (r["min_cost_base"], r["min_cost_per_level"])
            for r in _query(conn, "SELECT enchantment_id, min_cost_base, min_cost_per_level FROM enchantment_costs")}


def db_load_conflicts(conn):
    """set of (enchantment_a, enchantment_b) pairs that cannot be combined"""
    return {(r["enchantment_a"], r["enchantment_b"])
            for r in _query(conn, "SELECT enchantment_a, enchantment_b FROM enchantment_conflicts")}


def db_load_stats(conn):
    """{(tool, material): {durability, attack_damage, enchantability}} in table order"""
    return {(r["tool"], r["material"]): r
            for r in _query(conn, "SELECT tool, material, durability, attack_damage, enchantability"
                                  "  FROM item_stats ORDER BY item_stat_id")}


# ---- accounts ------------------------------------------------------------
def hash_password(password, salt=None):
    """Return 'salt$hash' (PBKDF2-SHA256). The plain password is never stored."""
    salt = salt or os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()
    return f"{salt}${digest}"


def check_password(password, stored):
    try:
        salt, _ = stored.split("$", 1)
    except ValueError:
        return False
    return hmac.compare_digest(hash_password(password, salt), stored)


def db_signup(conn, username, email, password):
    """Create an account. Raises ValueError if the username or email is already taken."""
    taken = _query(conn, "SELECT username, email FROM players WHERE username = %s OR email = %s",
                   (username, email))
    if taken:
        raise ValueError("That username is already taken." if taken[0]["username"].lower() == username.lower()
                         else "That email is already registered.")
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO players (username, email, password_hash, joined_date)"
                    " VALUES (%s, %s, %s, CURDATE())", (username, email, hash_password(password)))
        return {"player_id": cur.lastrowid, "username": username}
    except mysql.connector.IntegrityError:
        raise ValueError("That username or email is already registered.") from None
    finally:
        cur.close()


def db_login(conn, username, password):
    """Return {'player_id', 'username'} if the credentials are right, otherwise None."""
    rows = _query(conn, "SELECT player_id, username, password_hash FROM players WHERE username = %s",
                  (username,))
    if rows and check_password(password, rows[0]["password_hash"]):
        return {"player_id": rows[0]["player_id"], "username": rows[0]["username"]}
    return None


# ---- builds --------------------------------------------------------------
def db_list_builds(conn, player_id):
    return _query(conn,
        "SELECT item_id, name, base, material, category FROM trial_items"
        " WHERE player_id = %s ORDER BY date_modified DESC, name", (player_id,))


def db_build_exists(conn, player_id, name):
    return bool(_query(conn, "SELECT item_id FROM trial_items WHERE player_id = %s AND name = %s",
                       (player_id, name)))


def db_load_build(conn, item_id):
    rows = _query(conn, "SELECT enchantment_id, enchantment_level FROM item_enchantments WHERE item_id = %s",
                  (item_id,))
    return {r["enchantment_id"]: r["enchantment_level"] for r in rows}


def db_save_build(conn, name, player_id, base, material, category, levels):
    """levels = {enchantment_id: level}. Overwrites the player's existing build with the same name.
    If anything fails, the whole save is rolled back."""
    cur = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        cur.execute("SELECT item_id FROM trial_items WHERE player_id = %s AND name = %s", (player_id, name))
        row = cur.fetchone()
        if row:
            item_id = row["item_id"]
            cur.execute("UPDATE trial_items SET base = %s, material = %s, category = %s, date_modified = CURDATE()"
                        " WHERE item_id = %s", (base, material, category, item_id))
            cur.execute("DELETE FROM item_enchantments WHERE item_id = %s", (item_id,))
        else:
            cur.execute("INSERT INTO trial_items (name, base, material, category, player_id, date_created, date_modified)"
                        " VALUES (%s, %s, %s, %s, %s, CURDATE(), CURDATE())",
                        (name, base, material, category, player_id))
            item_id = cur.lastrowid
        cur.executemany("INSERT INTO item_enchantments (item_id, enchantment_id, enchantment_level)"
                        " VALUES (%s, %s, %s)", [(item_id, eid, lvl) for eid, lvl in levels.items()])
        conn.commit()
        return item_id
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()


def db_account_builds(conn, username):
    """The Reports tab's table: reads directly from the vw_build_summary MySQL view."""
    return _query(
        conn,
        "SELECT item_id, build_name, tool, material, durability, attack_damage,"
        "       applied_enchantments, total_min_cost"
        "  FROM vw_build_summary"
        " WHERE username = %s"
        " ORDER BY build_name",
        (username,),
    )


def db_conflict_pairs(conn):
    """Reads human-readable conflict pairs from the vw_conflict_pairs MySQL view."""
    return _query(
        conn,
        "SELECT enchantment_1, enchantment_2, category"
        "  FROM vw_conflict_pairs"
        " ORDER BY category, enchantment_1, enchantment_2",
    )

def db_delete_build(conn, item_id, player_id):
    """Delete a build (its enchantments go with it via ON DELETE CASCADE).
    The player_id check makes sure an account can only delete its own builds."""
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM trial_items WHERE item_id = %s AND player_id = %s", (item_id, player_id))
        return cur.rowcount
    finally:
        cur.close()


# --------------------------------------------------------------------------
# Build math (fill in with formulas later for build summary section)
# --------------------------------------------------------------------------
def applies(e, tool):
    return ALL_ITEMS in e.compat or tool.lower() in e.compat


def effect_text(e, level):
    """Text for the Lab table's last column."""
    return e.desc


TABLE_MAX_LEVEL = 30        # highest level an enchanting table slot can offer
MAX_BOOKSHELVES = 15        # bookshelves beyond 15 add nothing
ARMOR_TOOLS = ("Helmet", "Chestplate", "Leggings", "Boots")


def roman(n):
    return {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V"}.get(n, str(n))


def table_level_needed(min_cost, enchantability):
    """Lowest enchanting-table slot level (1-30) at which an enchantment with this minimum cost can
    appear on an item with this enchantability, or None if even a level-30 slot cannot reach it.

    Vanilla rule: the table turns the slot level into a 'modified level':
        modified = slot + 1 + rand(0..E//4) + rand(0..E//4), then times (1 +/- 0.15)
    An enchantment is offered only if modified >= its minimum cost. This uses the best-case rolls
    (both random numbers at their maximum, +15%), i.e. the lowest slot where it CAN appear."""
    bonus = 2 * (enchantability // 4)
    for slot in range(1, TABLE_MAX_LEVEL + 1):
        if ((slot + 1 + bonus) * 115 + 50) // 100 >= min_cost:      # integer form of round(x * 1.15)
            return slot
    return None


def bookshelves_for(slot):
    """Fewest bookshelves (0-15) that GUARANTEE a table slot of at least this level.
    With b bookshelves: base = rand(1..8) + b//2 + rand(0..b); the top slot is max(base, 2*b),
    so the lowest it can ever be is max(1 + b//2, 2*b)."""
    for b in range(MAX_BOOKSHELVES + 1):
        if max(1 + b // 2, 2 * b) >= slot:
            return b
    return MAX_BOOKSHELVES


def summarize(tool, rarity, build, by_name, costs, conflicts, stat):
    """Summary tile values. build = {enchantment name: level}; costs = {id: (base, per_level)};
    conflicts = {(id, id)}; stat = the item_stats row for this tool + material (or None).
    Returns display strings (None = show a dash) and a 'note' explaining what kind of build it is."""
    out = {"count": len(build), "levels": sum(build.values()),
           "books": None, "required": None, "attack": None, "dur": None, "note": ""}

    # ---- durability: Unbreaking gives (level + 1) x the uses on tools/weapons; armor uses
    #      1 / (0.6 + 0.4 / (level + 1)) (armor ignores damage only some of the time)
    if stat:
        base, unb = int(stat["durability"]), build.get("Unbreaking", 0)
        eff = base / (0.6 + 0.4 / (unb + 1)) if tool in ARMOR_TOOLS else base * (unb + 1)
        out["dur"] = f"{round(eff):,}" + (f"  (base {base:,})" if unb else "")

        # ---- attack: item damage (+1 hand) + Sharpness (1 + 0.5 per level above I);
        #      Bow arrows: x (1 + 25% x (Power level + 1)).  Hits against specific mobs
        #      (Smite, Bane, Impaling) and smash-attack bonuses are not counted.
        atk = stat["attack_damage"]
        if atk is not None:
            atk = float(atk)
            if "Power" in build:
                atk *= 1 + 0.25 * (build["Power"] + 1)
            if "Sharpness" in build:
                atk += 1.0 + 0.5 * (build["Sharpness"] - 1)
            out["attack"] = f"{atk:.1f}  ({atk / 2:g} hearts)"

    if not build:
        out["note"] = "Add enchantments to see whether this build can be made at an enchanting table."
        return out

    # ---- can an enchanting table produce this build?
    ids = {by_name[n].id: n for n in build}
    clashes = [f"{ids[a]} + {ids[b]}" for a, b in sorted(conflicts) if a in ids and b in ids]
    problems, slots = [], []
    for name, lvl in build.items():
        e = by_name[name]
        if e.treasure or not e.obtainable:
            problems.append(f"{name} is a treasure enchantment (never offered by the table)")
            continue
        base, per = costs[e.id]
        min_cost = base + per * (lvl - 1)
        slot = table_level_needed(min_cost, stat["enchantability"]) if stat else None
        if slot is None:
            problems.append(f"{name} {roman(lvl)} is out of reach of a level-{TABLE_MAX_LEVEL} table")
        else:
            slots.append(slot)
    problems += [f"{c} cannot be on the same item" for c in clashes]

    if rarity != "Common":
        out["note"] = ("Theoretical build: the rarity is not Common, so it cannot be made at an enchanting "
                       "table. It could only be obtained if found in a world.")
    elif problems:
        out["note"] = ("Common build, but an enchanting table cannot make it: " + "; ".join(problems)
                       + ". Treated as a theoretical build.")
    else:
        need = max(slots)
        out["required"] = f"Level {need}"
        out["books"] = f"{bookshelves_for(need)} of {MAX_BOOKSHELVES}"
        out["note"] = ("Craftable build: table level = the lowest slot where the hardest enchantment can appear "
                       "(best-case rolls). Bookshelves = the fewest that guarantee that slot. Extra enchantments "
                       "are combined with books on an anvil (anvil XP not included).")
    if rarity != "Common" and clashes:
        out["note"] += " Warning: " + "; ".join(clashes) + " cannot normally be on the same item."
    return out


def show(v):
    return "\u2014" if v in (None, "") else str(v)


# ==========================================
# GLOBAL THEME CONFIGURATION
# ==========================================

COLORS = {
    "background": "#12131A",
    "surface": "#1C1E29",
    "surface_light": "#282B38",
    "primary": "#A78BFA",
    "primary_hover": "#C4B5FD",
    "secondary": "#38BDF8",
    "text": "#F4F4F5",
    "text_secondary": "#A1A1AA",
    "border": "#373A4A",
}

FONTS = {
    "title": ("Segoe UI", 24, "bold"),
    "heading": ("Segoe UI", 14, "bold"),
    "subheading": ("Segoe UI", 12, "bold"),
    "body": ("Segoe UI", 10),
    "small": ("Segoe UI", 8),
    "button": ("Segoe UI", 10, "bold"),
}

# Rarity colors, tuned to stay readable on the dark background
RARITIES = {"Common": COLORS["text_secondary"], "Uncommon": "#FACC15",
            "Rare": COLORS["secondary"], "Epic": COLORS["primary"]}


def apply_theme(root):
    """Configure every ttk widget style (and the few plain tk widgets) from COLORS / FONTS."""
    c, f = COLORS, FONTS
    style = ttk.Style(root)
    style.theme_use("clam")   # the only built-in theme that honors custom colors on every platform

    root.configure(bg=c["background"])

    # Dropdown list of the Combobox is a plain tk Listbox, so it is themed through the option database
    root.option_add("*TCombobox*Listbox.background", c["surface_light"])
    root.option_add("*TCombobox*Listbox.foreground", c["text"])
    root.option_add("*TCombobox*Listbox.selectBackground", c["primary"])
    root.option_add("*TCombobox*Listbox.selectForeground", c["background"])
    root.option_add("*TCombobox*Listbox.font", f["body"])

    # ---- base defaults for everything
    style.configure(".", background=c["background"], foreground=c["text"], font=f["body"],
                    bordercolor=c["border"], lightcolor=c["border"], darkcolor=c["border"],
                    troughcolor=c["surface"], focuscolor=c["primary"], insertcolor=c["text"])
    style.map(".", foreground=[("disabled", c["text_secondary"])])

    # ---- frames and labels
    style.configure("TFrame", background=c["background"])
    style.configure("TLabel", background=c["background"], foreground=c["text"], font=f["body"])
    style.configure("Muted.TLabel", foreground=c["text_secondary"], font=f["small"])
    style.configure("Header.TLabel", font=f["subheading"])
    style.configure("Value.TLabel", font=f["subheading"])

    style.configure("TLabelframe", background=c["background"], bordercolor=c["border"],
                    lightcolor=c["border"], darkcolor=c["border"], borderwidth=1, relief="solid")
    style.configure("TLabelframe.Label", background=c["background"], foreground=c["primary"],
                    font=f["subheading"])

    # ---- sidebar
    style.configure("Sidebar.TFrame", background=c["surface"], relief="solid", borderwidth=1,
                    bordercolor=c["border"], lightcolor=c["border"], darkcolor=c["border"])
    style.configure("SideInner.TFrame", background=c["surface"])
    style.configure("SideTitle.TLabel", background=c["surface"], foreground=c["primary"], font=f["title"])
    style.configure("SideHead.TLabel", background=c["surface"], foreground=c["secondary"], font=f["subheading"])
    style.configure("SideBody.TLabel", background=c["surface"], foreground=c["text_secondary"], font=f["body"])

    # ---- cards (Archive tab)
    style.configure("Card.TFrame", background=c["surface"], relief="solid", borderwidth=1,
                    bordercolor=c["border"], lightcolor=c["border"], darkcolor=c["border"])
    style.configure("Card.TLabel", background=c["surface"], foreground=c["text"], font=f["body"])
    style.configure("CardTitle.TLabel", background=c["surface"], foreground=c["text"], font=f["subheading"])
    style.configure("CardMuted.TLabel", background=c["surface"], foreground=c["text_secondary"], font=f["small"])
    style.configure("CardTag.TLabel", background=c["surface"], foreground=c["secondary"], font=f["small"])

    # ---- buttons
    style.configure("TButton", background=c["surface_light"], foreground=c["text"], font=f["button"],
                    padding=(14, 6), borderwidth=1, relief="flat", focusthickness=0)
    style.map("TButton",
              background=[("pressed", c["border"]), ("active", c["border"])],
              bordercolor=[("active", c["primary"])])
    style.configure("Accent.TButton", background=c["primary"], foreground=c["background"],
                    bordercolor=c["primary"], lightcolor=c["primary"], darkcolor=c["primary"])
    style.map("Accent.TButton",
              background=[("pressed", c["primary_hover"]), ("active", c["primary_hover"])],
              bordercolor=[("active", c["primary_hover"])])

    # ---- inputs
    field = dict(fieldbackground=c["surface_light"], background=c["surface_light"], foreground=c["text"],
                 bordercolor=c["border"], lightcolor=c["border"], darkcolor=c["border"],
                 insertcolor=c["text"], selectbackground=c["primary"], selectforeground=c["background"],
                 padding=6)
    style.configure("TEntry", **field)
    style.configure("TCombobox", arrowcolor=c["primary"], **field)
    style.configure("TSpinbox", arrowcolor=c["primary"], **field)
    for w in ("TEntry", "TCombobox", "TSpinbox"):
        style.map(w,
                  bordercolor=[("focus", c["primary"])],
                  lightcolor=[("focus", c["primary"])],
                  darkcolor=[("focus", c["primary"])])
    # readonly comboboxes/spinboxes otherwise fall back to a white field
    for w in ("TCombobox", "TSpinbox"):
        style.map(w,
                  fieldbackground=[("readonly", c["surface_light"]), ("disabled", c["surface"])],
                  foreground=[("readonly", c["text"])],
                  selectbackground=[("readonly", c["surface_light"])],
                  selectforeground=[("readonly", c["text"])],
                  arrowcolor=[("active", c["primary_hover"])])
        
    # styles tabs to match the rest of the app
    style.map("TNotebook.Tab",
              background=[("selected", c["surface_light"]), ("active", c["surface_light"])],
              foreground=[("selected", c["primary"]), ("active", c["text"])],
              expand=[("selected", (0, 0, 0, 0)), ("!selected", (0, 0, 0, 0))])

    # ---- treeview (build table)
    style.configure("Treeview", background=c["surface"], fieldbackground=c["surface"],
                    foreground=c["text"], font=f["body"], rowheight=30, borderwidth=0)
    style.map("Treeview",
              background=[("selected", c["primary"])],
              foreground=[("selected", c["background"])])
    style.configure("Treeview.Heading", background=c["surface_light"], foreground=c["secondary"],
                    font=f["subheading"], relief="flat", padding=(8, 6))
    style.map("Treeview.Heading", background=[("active", c["border"])])

    # ---- scrollbars (in case any widget gets one later)
    style.configure("Vertical.TScrollbar", background=c["surface_light"], troughcolor=c["surface"],
                    arrowcolor=c["text_secondary"], bordercolor=c["surface"])
    style.map("Vertical.TScrollbar", background=[("active", c["border"])])

    return style


# --------------------------------------------------------------------------
# UI
# --------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Minecraft Enchantment Lab")
        self.geometry("1120x840")
        self.minsize(1000, 720)
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        apply_theme(self)

        self.build = {}          # enchantment name -> level
        self.saved_rows = []     # rows from trial_items
        self.user = None         # {"player_id", "username"} when logged in, otherwise None (guest)
        self.guest_builds = []   # builds saved while logged out: memory only, gone when the app closes
        self.conn, self.enchants, startup_error = None, [], None
        self.costs, self.conflicts, self.stats = {}, set(), {}
        try:
            self.conn = db_connect()
            self.enchants = db_load_enchants(self.conn)
            self.costs = db_load_costs(self.conn)
            self.conflicts = db_load_conflicts(self.conn)
            self.stats = db_load_stats(self.conn)
        except Exception as exc:  # noqa: BLE001 - show any connection problem to the user
            startup_error = str(exc)
        self.by_name = {e.name: e for e in self.enchants}
        self.by_id = {e.id: e for e in self.enchants}

        # materials available for each tool (from item_stats), in table order
        self.materials = {}
        for tool_name, material in self.stats:
            self.materials.setdefault(tool_name, []).append(material)

        # every item type named in `compatibility`, in order of first appearance
        self.tools = []
        for e in self.enchants:
            for c in e.compat:
                if c != ALL_ITEMS and c.title() not in self.tools:
                    self.tools.append(c.title())

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self.build_sidebar()

        self.tabs = ttk.Notebook(self)
        self.tabs.grid(row=0, column=1, sticky="nsew", padx=8, pady=8)
        self.lab_tab = ttk.Frame(self.tabs, padding=14)
        self.archive_tab = ttk.Frame(self.tabs, padding=14)
        self.reports_tab = ttk.Frame(self.tabs, padding=14)
        self.tabs.add(self.lab_tab, text="Lab")            # initial tab
        self.tabs.add(self.archive_tab, text="Archive")
        self.tabs.add(self.reports_tab, text="Reports")
        self.equalize_tabs()

        self.build_lab_tab()
        self.build_archive_tab()
        self.build_reports_tab()
        self.update_account_ui()
        self.on_tool_change()
        self.refresh_saved()

        if startup_error:
            self.after(300, lambda: messagebox.showerror("Database connection", startup_error))

    def on_close(self):
        if self.conn is not None:
            try:
                self.conn.close()
            except Exception:  # noqa: BLE001
                pass
        self.destroy()

    # ---------------- Sidebar ----------------
    def build_sidebar(self):
        side = ttk.Frame(self, style="Sidebar.TFrame", padding=20)
        side.grid(row=0, column=0, sticky="ns", padx=(8, 0), pady=8)
        ttk.Label(side, text="Enchantment Lab", style="SideTitle.TLabel", wraplength=210,
                  justify="left").pack(anchor="w", pady=(0, 18))
        sections = (
            ("Lab", "Build and test enchanted gear. Pick a player, tool and rarity, add enchantments and "
                    "levels, review the build summary, and save builds to the MySQL database."),
            ("Archive", "Browse every enchantment as a card, with its max level, compatible items, "
                        "weight, and availability."),
            ("Reports", "See the builds saved to your account, with their dates and enchantments, "
                        "and delete the ones you no longer want."),
        )
        for head, body in sections:
            ttk.Label(side, text=head, style="SideHead.TLabel").pack(anchor="w", pady=(0, 2))
            ttk.Label(side, text=body, style="SideBody.TLabel", wraplength=210,
                      justify="left").pack(anchor="w", pady=(0, 16))
        self.build_account_panel(side)

    # ---------------- Account (login / signup) ----------------
    def build_account_panel(self, side):
        ttk.Label(side, text="Account", style="SideHead.TLabel").pack(anchor="w", pady=(0, 2))
        self.account_msg = ttk.Label(side, style="SideBody.TLabel", wraplength=210, justify="left")
        self.account_msg.pack(anchor="w", pady=(0, 8))

        # shown while logged out
        self.login_box = ttk.Frame(side, style="SideInner.TFrame")
        self.login_user, self.login_pw = tk.StringVar(), tk.StringVar()
        ttk.Label(self.login_box, text="Username", style="SideBody.TLabel").pack(anchor="w")
        user_entry = ttk.Entry(self.login_box, textvariable=self.login_user, width=24)
        user_entry.pack(fill="x", pady=(0, 6))
        ttk.Label(self.login_box, text="Password", style="SideBody.TLabel").pack(anchor="w")
        pw_entry = ttk.Entry(self.login_box, textvariable=self.login_pw, show="\u2022", width=24)
        pw_entry.pack(fill="x", pady=(0, 8))
        pw_entry.bind("<Return>", lambda e: self.do_login())
        ttk.Button(self.login_box, text="Log in", style="Accent.TButton", command=self.do_login).pack(fill="x")
        ttk.Button(self.login_box, text="Sign up", command=self.open_signup).pack(fill="x", pady=(6, 0))

        # shown while logged in
        self.logout_box = ttk.Frame(side, style="SideInner.TFrame")
        ttk.Button(self.logout_box, text="Log out", command=self.do_logout).pack(fill="x")

    def update_account_ui(self):
        self.login_box.pack_forget()
        self.logout_box.pack_forget()
        if self.user:
            self.account_msg.config(text=f"Signed in as {self.user['username']}. Your builds are saved to "
                                         "your account.")
            self.logout_box.pack(anchor="w", fill="x")
        else:
            self.account_msg.config(text="Not logged in. Builds you save now disappear when you close "
                                         "the app. Log in or sign up to keep them.")
            self.login_box.pack(anchor="w", fill="x")
        self.refresh_saved()
        self.refresh_reports()

    def do_login(self):
        if self.conn is None:
            return messagebox.showwarning("No database", "Not connected to the database.")
        username, password = self.login_user.get().strip(), self.login_pw.get()
        if not username or not password:
            return messagebox.showwarning("Log in", "Enter your username and password.")
        try:
            user = db_login(self.conn, username, password)
        except Exception as exc:  # noqa: BLE001
            return messagebox.showerror("Log in failed", str(exc))
        if user is None:
            return messagebox.showerror("Log in failed", "Wrong username or password.")
        self.user = user
        self.login_user.set("")
        self.login_pw.set("")
        self.update_account_ui()

    def do_logout(self):
        self.user = None
        self.update_account_ui()

    def open_signup(self):
        if self.conn is None:
            return messagebox.showwarning("No database", "Not connected to the database.")
        win = tk.Toplevel(self)
        win.title("Sign up")
        win.configure(bg=COLORS["background"])
        win.resizable(False, False)
        win.transient(self)
        box = ttk.Frame(win, padding=20)
        box.pack()
        vars_ = {k: tk.StringVar() for k in ("username", "email", "password", "confirm")}
        for label, key, secret in (("Username", "username", False), ("Email", "email", False),
                                   ("Password (6+ characters)", "password", True),
                                   ("Confirm password", "confirm", True)):
            ttk.Label(box, text=label, style="Muted.TLabel").pack(anchor="w")
            ttk.Entry(box, textvariable=vars_[key], width=32, show="\u2022" if secret else "").pack(
                fill="x", pady=(0, 8))

        def submit():
            u, em, pw, cf = (vars_[k].get().strip() if k not in ("password", "confirm") else vars_[k].get()
                             for k in ("username", "email", "password", "confirm"))
            if not 3 <= len(u) <= 30:
                return messagebox.showwarning("Sign up", "Username must be 3 to 30 characters.", parent=win)
            if "@" not in em or "." not in em.split("@")[-1] or len(em) > 80:
                return messagebox.showwarning("Sign up", "Enter a valid email address.", parent=win)
            if len(pw) < 6:
                return messagebox.showwarning("Sign up", "Password must be at least 6 characters.", parent=win)
            if pw != cf:
                return messagebox.showwarning("Sign up", "The passwords do not match.", parent=win)
            try:
                self.user = db_signup(self.conn, u, em, pw)
            except ValueError as exc:
                return messagebox.showwarning("Sign up", str(exc), parent=win)
            except Exception as exc:  # noqa: BLE001
                return messagebox.showerror("Sign up failed", str(exc), parent=win)
            win.destroy()
            self.update_account_ui()
            messagebox.showinfo("Welcome", f"Account created. You are signed in as {u}.")

        ttk.Button(box, text="Create account", style="Accent.TButton", command=submit).pack(fill="x", pady=(6, 0))
        win.grab_set()

    def equalize_tabs(self):
        """Give both tab buttons the same width by padding each according to its text width."""
        from tkinter import font as tkfont
        fnt = tkfont.Font(font=FONTS["button"])
        texts = {tab: self.tabs.tab(tab, "text") for tab in self.tabs.tabs()}
        widest = max(fnt.measure(t) for t in texts.values())
        for tab, text in texts.items():
            pad_x = 28 + (widest - fnt.measure(text)) // 2
            self.tabs.tab(tab, padding=(pad_x, 8))

    # ---------------- Lab tab ----------------
    def build_lab_tab(self):
        t = self.lab_tab

        # -- Build details
        top = ttk.LabelFrame(t, text="Build", padding=12)
        top.pack(fill="x")
        top.columnconfigure((0, 1, 2, 3), weight=1, uniform="top")
        self.name_var = tk.StringVar()
        self.tool_var = tk.StringVar()
        self.material_var = tk.StringVar()
        self.rarity_var = tk.StringVar(value="Common")
        self.name_var.trace_add("write", lambda *a: self.refresh_summary())

        for col, text in enumerate(("Build name", "Tool", "Material", "Rarity")):
            ttk.Label(top, text=text, style="Muted.TLabel").grid(
                row=0, column=col, sticky="w", padx=(0 if col == 0 else 8, 0), pady=(0, 2))
        ttk.Entry(top, textvariable=self.name_var).grid(row=1, column=0, sticky="ew")
        tool_cb = ttk.Combobox(top, textvariable=self.tool_var, values=self.tools, state="readonly")
        tool_cb.grid(row=1, column=1, sticky="ew", padx=(8, 0))
        tool_cb.bind("<<ComboboxSelected>>", lambda e: self.on_tool_change())
        self.material_cb = ttk.Combobox(top, textvariable=self.material_var, state="readonly")
        self.material_cb.grid(row=1, column=2, sticky="ew", padx=(8, 0))
        self.material_cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_summary())
        rarity_cb = ttk.Combobox(top, textvariable=self.rarity_var, values=list(RARITIES), state="readonly")
        rarity_cb.grid(row=1, column=3, sticky="ew", padx=(8, 0))
        rarity_cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_summary())

        ttk.Label(top, text="Saved builds", style="Muted.TLabel").grid(row=2, column=0, sticky="w", pady=(12, 2))
        self.saved_var = tk.StringVar()
        self.saved_cb = ttk.Combobox(top, textvariable=self.saved_var, state="readonly")
        self.saved_cb.grid(row=3, column=0, columnspan=3, sticky="ew")
        ttk.Button(top, text="Load", command=self.load_build).grid(row=3, column=3, sticky="w", padx=(8, 0))

        # -- Enchantments
        ench = ttk.LabelFrame(t, text="Enchantments", padding=12)
        ench.pack(fill="both", expand=True, pady=(12, 0))
        ench.columnconfigure(0, weight=1)
        ench.rowconfigure(1, weight=1)

        add_row = ttk.Frame(ench)
        add_row.grid(row=0, column=0, columnspan=2, sticky="ew")
        add_row.columnconfigure(0, weight=1)
        self.ench_var = tk.StringVar()
        self.ench_cb = ttk.Combobox(add_row, textvariable=self.ench_var, state="readonly")
        self.ench_cb.grid(row=0, column=0, sticky="ew")
        self.ench_cb.bind("<<ComboboxSelected>>", lambda e: self.on_ench_pick())
        ttk.Label(add_row, text="Level", style="Muted.TLabel").grid(row=0, column=1, padx=(10, 4))
        self.level_var = tk.IntVar(value=1)
        self.level_sp = ttk.Spinbox(add_row, from_=1, to=1, width=4, textvariable=self.level_var, state="readonly")
        self.level_sp.grid(row=0, column=2)
        ttk.Button(add_row, text="Add", style="Accent.TButton", command=self.add_enchant).grid(
            row=0, column=3, padx=(10, 0))

        self.table = ttk.Treeview(ench, columns=("name", "level", "effect"), show="headings", height=6, selectmode="browse")
        for key, label, width, anchor in (("name", "Enchantment", 170, "w"), ("level", "Level", 70, "center"),
                                          ("effect", "Effect", 340, "w")):
            self.table.heading(key, text=label)
            self.table.column(key, width=width, anchor=anchor, stretch=(key == "effect"))
        self.table.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(10, 0))
        ttk.Button(ench, text="Remove selected", command=self.remove_enchant).grid(row=2, column=0, sticky="w", pady=(8, 0))
        ttk.Button(ench, text="Save build", style="Accent.TButton", command=self.save_build).grid(
            row=2, column=1, sticky="e", pady=(8, 0))

        # -- Summary
        summ = ttk.LabelFrame(t, text="Build summary", padding=(12, 6, 12, 4))
        summ.pack(fill="x", pady=(12, 0))
        summ.columnconfigure((0, 1, 2, 3), weight=1, uniform="tile")
        self.header_lbl = ttk.Label(summ, style="Header.TLabel")
        self.header_lbl.grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 4))

        self.tiles = {}
        layout = [("count", "Enchantments"), ("levels", "Total enchantment levels"),
                  ("books", "Bookshelves required"), ("required", "Enchanting table level"),
                  ("attack", "Theorized attack strength"), ("dur", "Durability")]
        for i, (key, label) in enumerate(layout):
            row, col = divmod(i, 4)
            tile = ttk.Frame(summ, padding=(0, 0, 0, 4))
            tile.grid(row=row + 1, column=col, sticky="ew")
            ttk.Label(tile, text=label, style="Muted.TLabel").pack(anchor="w")
            lbl = ttk.Label(tile, style="Value.TLabel", justify="left")
            lbl.pack(anchor="w")
            self.tiles[key] = lbl

        # one line saying whether this is a craftable or a theoretical build (and why)
        self.mode_lbl = ttk.Label(summ, style="Muted.TLabel", justify="left", wraplength=700)
        self.mode_lbl.grid(row=3, column=0, columnspan=4, sticky="w", pady=(0, 2))
        summ.bind("<Configure>", lambda e: self.mode_lbl.config(wraplength=max(300, e.width - 30)))

    def on_tool_change(self):
        tool = self.tool_var.get()
        names = [e.name for e in self.enchants if tool and applies(e, tool)]
        dropped = [n for n in self.build if n not in names]
        for n in dropped:
            del self.build[n]
        if dropped:
            messagebox.showinfo("Build updated", f"Removed (not compatible with {tool}): {', '.join(dropped)}")
        mats = self.materials.get(tool, [])
        self.material_cb["values"] = mats
        if self.material_var.get() not in mats:
            self.material_var.set("Diamond" if "Diamond" in mats else (mats[0] if mats else ""))
        self.ench_cb["values"] = names
        self.ench_var.set("")
        self.level_sp.config(to=1)
        self.level_var.set(1)
        self.refresh_table()

    def on_ench_pick(self):
        mx = self.by_name[self.ench_var.get()].max_level
        self.level_sp.config(to=mx)
        self.level_var.set(mx)

    def add_enchant(self):
        name = self.ench_var.get()
        if not name:
            return messagebox.showinfo("Pick an enchantment", "Choose a tool, then an enchantment from the dropdown.")
        self.build[name] = max(1, min(int(self.level_var.get()), self.by_name[name].max_level))
        self.refresh_table()

    def remove_enchant(self):
        sel = self.table.selection()
        if sel:
            self.build.pop(sel[0], None)
            self.refresh_table()

    def refresh_table(self):
        self.table.delete(*self.table.get_children())
        for name, lvl in self.build.items():
            self.table.insert("", "end", iid=name, values=(name, lvl, effect_text(self.by_name[name], lvl)))
        self.refresh_summary()

    def refresh_summary(self):
        tool, rarity, material = self.tool_var.get(), self.rarity_var.get(), self.material_var.get()
        stat = self.stats.get((tool, material))
        s = summarize(tool, rarity, self.build, self.by_name, self.costs, self.conflicts, stat)
        name = self.name_var.get().strip() or "Unnamed build"
        shown = "" if material in ("", "Standard") else material + " "
        self.header_lbl.config(text=f"{name}  \u2022  {rarity} {shown}{tool}".rstrip(), foreground=RARITIES[rarity])
        for key, lbl in self.tiles.items():
            lbl.config(text=show(s.get(key)))
        self.mode_lbl.config(text=s["note"])


    # ---------------- Save / load (trial_items + item_enchantments) ----------------
    def refresh_saved(self):
        """Fill the Saved builds dropdown: the account's builds, or this session's guest builds."""
        self.saved_rows = []
        if self.user is not None and self.conn is not None:
            try:
                self.saved_rows = db_list_builds(self.conn, self.user["player_id"])
            except Exception as exc:  # noqa: BLE001
                messagebox.showerror("Database error", f"Couldn't read saved builds:\n{exc}")
        elif self.user is None:
            self.saved_rows = list(self.guest_builds)
        self.saved_cb["values"] = [f"{r['name']}  \u2014  {r['base'] or ''}" for r in self.saved_rows]
        self.saved_var.set("")

    def save_build(self):
        name, tool = self.name_var.get().strip(), self.tool_var.get()
        if not name:
            return messagebox.showwarning("Name needed", "Give your build a name.")
        if not tool:
            return messagebox.showwarning("Tool needed", "Choose a tool first.")
        if not self.build:
            return messagebox.showwarning("Empty build", "Add at least one enchantment first.")
        levels = {self.by_name[n].id: lvl for n, lvl in self.build.items()}
        rarity, material = self.rarity_var.get(), self.material_var.get() or "Standard"

        if self.user is None:      # guest: memory only
            existing = next((r for r in self.guest_builds if r["name"] == name), None)
            if existing and not messagebox.askyesno(
                    "Overwrite?", f'A build named "{name}" already exists. Overwrite it?'):
                return
            row = {"item_id": None, "name": name, "base": tool, "material": material,
                   "category": rarity, "levels": levels}
            if existing:
                self.guest_builds[self.guest_builds.index(existing)] = row
            else:
                self.guest_builds.append(row)
            self.refresh_saved()
            return messagebox.showinfo("Saved for this session",
                                       f'"{name}" is kept only until you close the app.\n'
                                       "Log in or sign up to save builds to your account.")

        if self.conn is None:
            return messagebox.showwarning("No database", "Not connected to the database.")
        try:
            pid = self.user["player_id"]
            if db_build_exists(self.conn, pid, name) and not messagebox.askyesno(
                    "Overwrite?", f'You already have a build named "{name}". Overwrite it?'):
                return
            db_save_build(self.conn, name, pid, tool, material, rarity, levels)
        except Exception as exc:  # noqa: BLE001
            return messagebox.showerror("Save failed", str(exc))
        self.refresh_saved()
        self.refresh_reports()
        messagebox.showinfo("Saved", f'Saved "{name}" to your account.')

    def load_build(self):
        idx = self.saved_cb.current()
        if idx < 0:
            return messagebox.showinfo("Pick a build", "Choose a saved build from the dropdown first.")
        row = self.saved_rows[idx]
        if row["base"] not in self.tools:
            return messagebox.showwarning("Can't load", f'Unknown tool "{row["base"]}" for this build.')
        try:
            levels = row["levels"] if row["item_id"] is None else db_load_build(self.conn, row["item_id"])
        except Exception as exc:  # noqa: BLE001
            return messagebox.showerror("Load failed", str(exc))
        self.build.clear()
        self.tool_var.set(row["base"])
        self.on_tool_change()
        if row.get("material") in self.materials.get(row["base"], []):
            self.material_var.set(row["material"])
        if row["category"] in RARITIES:
            self.rarity_var.set(row["category"])
        self.name_var.set(row["name"])
        self.build = {self.by_id[eid].name: lvl for eid, lvl in levels.items() if eid in self.by_id}
        self.refresh_table()

    # ---------------- Archive tab ----------------
    def build_archive_tab(self):
        t = self.archive_tab
        t.columnconfigure(0, weight=1)
        t.rowconfigure(0, weight=1)

        # No scrollbar: the Archive scrolls with the trackpad / mouse wheel (see on_wheel).
        # yscrollincrement=1 makes one scroll "unit" exactly 1 pixel.
        # tk.Canvas is not a ttk widget, so it needs its background set directly.
        self.canvas = tk.Canvas(t, highlightthickness=0, yscrollincrement=1, bg=COLORS["background"])
        self.canvas.grid(row=0, column=0, sticky="nsew")

        grid = ttk.Frame(self.canvas)
        win = self.canvas.create_window((0, 0), window=grid, anchor="nw")
        grid.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(win, width=e.width))
        self.bind_all("<MouseWheel>", self.on_wheel)                                  # Mac + Windows
        self.bind_all("<Button-4>", lambda e: self.canvas.yview_scroll(-60, "units"))  # Linux up
        self.bind_all("<Button-5>", lambda e: self.canvas.yview_scroll(60, "units"))   # Linux down
        try:  # Newer Tk (8.7 / 9) on Mac sends trackpad swipes as <TouchpadScroll>, not <MouseWheel>
            self.bind_all("<TouchpadScroll>", self.on_touchpad)
        except tk.TclError:
            pass  # older Tk doesn't have this event; <MouseWheel> covers it

        cols = 2
        for c in range(cols):
            grid.columnconfigure(c, weight=1, uniform="card")
        for i, e in enumerate(self.enchants):
            r, c = divmod(i, cols)
            self.make_card(grid, e).grid(row=r, column=c, sticky="nsew", padx=6, pady=6)

    def make_card(self, parent, e):
        card = ttk.Frame(parent, padding=14, style="Card.TFrame")
        ttk.Label(card, text=e.name, style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(card, text=f"{e.type}  \u2022  Max level {e.max_level}",
                  style="CardMuted.TLabel").pack(anchor="w", pady=(2, 0))
        items = "All durable items" if ALL_ITEMS in e.compat else ", ".join(c.title() for c in e.compat)
        ttk.Label(card, text=items, style="CardMuted.TLabel", wraplength=320,
                  justify="left").pack(anchor="w", pady=(0, 8))
        ttk.Label(card, text=e.desc, style="Card.TLabel", wraplength=320, justify="left").pack(anchor="w")

        tags = []
        if e.treasure:
            tags.append("Treasure")
        if e.curse:
            tags.append("Curse")
        if not e.obtainable:
            tags.append("Not obtainable")
        if e.edition and e.edition != "Both":
            tags.append(f"{e.edition} only")
        tags.append(f"Weight {e.weight}")
        ttk.Label(card, text="  \u2022  ".join(tags), style="CardTag.TLabel", wraplength=320,
                  justify="left").pack(anchor="w", pady=(8, 0))
        return card

    # ---------------- Reports tab (the logged-in account's builds) ----------------
    def build_reports_tab(self):
        t = self.reports_tab
        t.columnconfigure(0, weight=1)
        t.rowconfigure(1, weight=1)

        bar = ttk.Frame(t)
        bar.grid(row=0, column=0, columnspan=2, sticky="ew")
        bar.columnconfigure(0, weight=1)
        self.reports_title = ttk.Label(bar, style="Header.TLabel")
        self.reports_title.grid(row=0, column=0, sticky="w")
        ttk.Button(bar, text="View Conflicts", command=self.open_conflicts).grid(row=0, column=1, padx=(0, 8))
        ttk.Button(bar, text="Refresh", command=self.refresh_reports).grid(row=0, column=2, padx=(0, 8))
        self.delete_btn = ttk.Button(bar, text="Delete selected build", style="Accent.TButton",
                                     command=self.delete_selected_build)
        self.delete_btn.grid(row=0, column=3)

        cols = (
            ("build_name", "Build", 150, "w"),
            ("tool", "Tool", 90, "w"),
            ("material", "Material", 85, "w"),
            ("durability", "Durability", 85, "center"),
            ("attack_damage", "Attack", 70, "center"),
            ("applied_enchantments", "Enchantments", 280, "w"),
            ("total_min_cost", "Min Cost", 80, "center"),
        )
        self.report_cols = [c[0] for c in cols]
        self.builds_tree = ttk.Treeview(t, columns=self.report_cols, show="headings", selectmode="browse")
        for key, label, width, anchor in cols:
            self.builds_tree.heading(key, text=label)
            self.builds_tree.column(key, width=width, anchor=anchor, stretch=(key == "applied_enchantments"))
        self.builds_tree.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        ys = ttk.Scrollbar(t, orient="vertical", command=self.builds_tree.yview)
        ys.grid(row=1, column=1, sticky="ns", pady=(10, 0))
        self.builds_tree.configure(yscrollcommand=ys.set)

    def refresh_reports(self):
        self.builds_tree.delete(*self.builds_tree.get_children())
        if self.user is None or self.conn is None:
            self.reports_title.config(text="Log in to see your saved builds")
            self.delete_btn.state(["disabled"])
            return
        try:
            rows = db_account_builds(self.conn, self.user["username"])
        except Exception as exc:  # noqa: BLE001
            return messagebox.showerror("Report failed", str(exc))
        self.reports_title.config(text=f"{self.user['username']}\u2019s builds ({len(rows)})")
        self.delete_btn.state(["!disabled"])
        for r in rows:
            self.builds_tree.insert("", "end", iid=str(r["item_id"]),
                                    values=[show(r[c]) for c in self.report_cols])

    def open_conflicts(self):
        """Popup window displaying the vw_conflict_pairs MySQL view."""
        if self.conn is None:
            return messagebox.showwarning("No database", "Not connected to the database.")
        try:
            rows = db_conflict_pairs(self.conn)
        except Exception as exc:  # noqa: BLE001
            return messagebox.showerror("Query failed", str(exc))

        win = tk.Toplevel(self)
        win.title("Enchantment Conflicts (vw_conflict_pairs)")
        win.configure(bg=COLORS["background"])
        win.geometry("560x420")
        win.transient(self)

        frame = ttk.Frame(win, padding=14)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        tree = ttk.Treeview(frame, columns=("e1", "e2", "cat"), show="headings", selectmode="none")
        for key, label, width in (("e1", "Enchantment 1", 190), ("e2", "Enchantment 2", 190), ("cat", "Category", 110)):
            tree.heading(key, text=label)
            tree.column(key, width=width, anchor="w", stretch=(key != "cat"))
        tree.grid(row=0, column=0, sticky="nsew")
        ys = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        ys.grid(row=0, column=1, sticky="ns")
        tree.configure(yscrollcommand=ys.set)

        for r in rows:
            tree.insert("", "end", values=(r["enchantment_1"], r["enchantment_2"], r["category"]))

    def delete_selected_build(self):
        sel = self.builds_tree.selection()
        if not sel:
            return messagebox.showinfo("Pick a build", "Select a build in the table first.")
        name = self.builds_tree.item(sel[0], "values")[0]
        if not messagebox.askyesno("Delete build", f'Delete "{name}"? This also removes its enchantments '
                                                   "and cannot be undone."):
            return
        try:
            db_delete_build(self.conn, int(sel[0]), self.user["player_id"])
        except Exception as exc:  # noqa: BLE001
            return messagebox.showerror("Delete failed", str(exc))
        self.refresh_reports()
        self.refresh_saved()

    def on_wheel(self, event):
        if self.tabs.select() != str(self.archive_tab):
            return  # only scroll while the Archive tab is showing
        if self.tk.call("tk", "windowingsystem") == "aqua":
            step = -event.delta * 4              # Mac: small deltas that grow with swipe speed
        else:
            step = -int(event.delta * 2 / 3)     # Windows wheel: 120 per notch (= 80 pixels)
        self.canvas.yview_scroll(step, "units")

    def on_touchpad(self, event):
        if self.tabs.select() != str(self.archive_tab):
            return
        try:
            result = self.tk.call("tk::PreciseScrollDeltas", event.delta)  # (dx, dy) pixels moved
            _, dy = self.tk.splitlist(result)  # Tk may return a string or a pair
        except (tk.TclError, ValueError):
            return
        self.canvas.yview_scroll(-int(dy), "units")


if __name__ == "__main__":
    App().mainloop()