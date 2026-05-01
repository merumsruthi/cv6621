import sqlite3
db = sqlite3.connect('database.db')
db.row_factory = sqlite3.Row
cursor = db.cursor()
cursor.execute("SELECT * FROM withdrawal_requests")
rows = cursor.fetchall()
for row in rows:
    print(dict(row))
db.close()
