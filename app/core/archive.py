"""
SQLite tabanlı çekiliş arşivi.
Tüm çekiliş sonuçlarını ve meta bilgilerini kalıcı olarak saklar.
"""
import sqlite3
import json
from pathlib import Path
from datetime import datetime
from app.models.participant import Participant


SCHEMA = """
CREATE TABLE IF NOT EXISTS draws (
    id            TEXT PRIMARY KEY,
    title         TEXT DEFAULT '',
    date          TEXT NOT NULL,
    time          TEXT NOT NULL,
    source_file   TEXT DEFAULT '',
    total_count   INTEGER NOT NULL,
    winner_count  INTEGER NOT NULL,
    alt_count     INTEGER NOT NULL,
    column_names  TEXT NOT NULL,
    pre_hash      TEXT DEFAULT '',
    result_hash   TEXT DEFAULT '',
    pdf_path      TEXT DEFAULT '',
    notes         TEXT DEFAULT '',
    created_at    TEXT NOT NULL,
    server_seed   TEXT DEFAULT '',
    server_seed_commitment TEXT DEFAULT '',
    client_seed   TEXT DEFAULT '',
    algorithm     TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS draw_results (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    draw_id   TEXT NOT NULL,
    type      TEXT NOT NULL,
    rank      INTEGER NOT NULL,
    fields    TEXT NOT NULL,
    FOREIGN KEY(draw_id) REFERENCES draws(id)
);
"""


class Archive:
    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._connect() as conn:
            conn.executescript(SCHEMA)
            # Schema migrations for existing databases
            try:
                conn.execute("ALTER TABLE draws ADD COLUMN server_seed TEXT DEFAULT ''")
            except sqlite3.OperationalError:
                pass
            try:
                conn.execute("ALTER TABLE draws ADD COLUMN server_seed_commitment TEXT DEFAULT ''")
            except sqlite3.OperationalError:
                pass
            try:
                conn.execute("ALTER TABLE draws ADD COLUMN client_seed TEXT DEFAULT ''")
            except sqlite3.OperationalError:
                pass
            try:
                conn.execute("ALTER TABLE draws ADD COLUMN algorithm TEXT DEFAULT ''")
            except sqlite3.OperationalError:
                pass

    # ── Kayıt ──────────────────────────────────────────────────────────────
    def save_draw(
        self,
        draw_info: dict,
        winners:   list[Participant],
        alternates: list[Participant],
        column_names: list[str],
        title:   str = "",
        notes:   str = "",
        pdf_path: str = "",
        non_winners: list[Participant] = None,
    ) -> str:
        draw_id = draw_info["cekilis_id"]
        with self._connect() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO draws
                   (id, title, date, time, source_file, total_count,
                    winner_count, alt_count, column_names,
                    pre_hash, result_hash, pdf_path, notes, created_at,
                    server_seed, server_seed_commitment, client_seed, algorithm)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    draw_id,
                    title,
                    draw_info.get("tarih", ""),
                    draw_info.get("saat", ""),
                    draw_info.get("kaynak_dosya", ""),
                    draw_info.get("toplam_katilimci", 0),
                    len(winners),
                    len(alternates),
                    json.dumps(column_names, ensure_ascii=False),
                    draw_info.get("pre_hash", ""),
                    draw_info.get("result_hash", ""),
                    pdf_path,
                    notes,
                    datetime.now().isoformat(),
                    draw_info.get("server_seed", ""),
                    draw_info.get("server_seed_commitment", ""),
                    draw_info.get("client_seed", ""),
                    draw_info.get("algoritma", ""),
                )
            )
            # Sonuçları sil ve yeniden ekle.
            # Her kaydın fields JSON'una __row_index__ anahtarı gömülür;
            # bu sayede doğrulama anında orijinal havuz sırası %100 geri kazanılabilir.
            conn.execute("DELETE FROM draw_results WHERE draw_id=?", (draw_id,))
            for i, p in enumerate(winners):
                fields_with_idx = dict(p.fields)
                fields_with_idx["__row_index__"] = p.row_index
                conn.execute(
                    "INSERT INTO draw_results (draw_id,type,rank,fields) VALUES (?,?,?,?)",
                    (draw_id, "asil", i + 1, json.dumps(fields_with_idx, ensure_ascii=False))
                )
            for i, p in enumerate(alternates):
                fields_with_idx = dict(p.fields)
                fields_with_idx["__row_index__"] = p.row_index
                conn.execute(
                    "INSERT INTO draw_results (draw_id,type,rank,fields) VALUES (?,?,?,?)",
                    (draw_id, "yedek", i + 1, json.dumps(fields_with_idx, ensure_ascii=False))
                )
            if non_winners:
                for i, p in enumerate(non_winners):
                    fields_with_idx = dict(p.fields)
                    fields_with_idx["__row_index__"] = p.row_index
                    conn.execute(
                        "INSERT INTO draw_results (draw_id,type,rank,fields) VALUES (?,?,?,?)",
                        (draw_id, "kazanamayan", i + 1, json.dumps(fields_with_idx, ensure_ascii=False))
                    )
        return draw_id

    def update_pdf_path(self, draw_id: str, pdf_path: str):
        with self._connect() as conn:
            conn.execute("UPDATE draws SET pdf_path=? WHERE id=?", (pdf_path, draw_id))

    def update_title(self, draw_id: str, title: str):
        with self._connect() as conn:
            conn.execute("UPDATE draws SET title=? WHERE id=?", (title, draw_id))

    # ── Okuma ─────────────────────────────────────────────────────────────
    def list_draws(self) -> list[dict]:
        """En yeni çekilişten eskiye sıralı liste döner."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM draws ORDER BY created_at DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def get_draw(self, draw_id: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM draws WHERE id=?", (draw_id,)).fetchone()
        return dict(row) if row else None

    def get_results(self, draw_id: str, include_non_winners: bool = False) -> tuple:
        """
        Çekiliş sonuçlarını döner.

        ORDER BY id ASC (AUTOINCREMENT): Satırlar ekleme sırasıyla gelir.
        Bu sıra, çekiliş anında [asil → yedek → kazanamayan] grubunun
        kendi içindeki deterministik yazım sırasını korur.
        """
        with self._connect() as conn:
            rows = conn.execute(
                # id ASC = AUTOINCREMENT insert sırası = çekiliş anındaki yazım sırası
                "SELECT * FROM draw_results WHERE draw_id=? ORDER BY id ASC",
                (draw_id,)
            ).fetchall()

        winners, alternates, non_winners = [], [], []
        for row in rows:
            fields = json.loads(row["fields"])
            # __row_index__ anahtarı: save_draw tarafından gömülen orijinal sıra.
            # Eski kayıtlarda bu alan olmayabilir; fallback olarak rank kullanılır.
            original_row_index: int = int(fields.pop("__row_index__", row["rank"]))
            p = Participant(row_index=original_row_index, fields=fields)
            if row["type"] == "asil":
                winners.append(p)
            elif row["type"] == "yedek":
                alternates.append(p)
            elif row["type"] == "kazanamayan":
                non_winners.append(p)

        if include_non_winners:
            return winners, alternates, non_winners
        return winners, alternates

    def delete_draw(self, draw_id: str):
        with self._connect() as conn:
            conn.execute("DELETE FROM draw_results WHERE draw_id=?", (draw_id,))
            conn.execute("DELETE FROM draws WHERE id=?", (draw_id,))
