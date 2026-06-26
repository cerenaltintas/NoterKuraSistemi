import sqlite3
import os

db_path = "c:/Users/ASUS/MyProjects/noter-kura2/noter-kura/app_data/archive/kura_arsiv.db"
db = sqlite3.connect(db_path)
row = db.execute("SELECT server_seed, client_seed FROM draws WHERE id='52637bd2-5214-48ed-872f-2b5331837926'").fetchone()
if row:
    print('Server Seed Length:', len(row[0]))
    print('Client Seed Length:', len(row[1]))
    print('Server:', row[0])
    print('Client:', row[1])
else:
    print('Draw not found!')
