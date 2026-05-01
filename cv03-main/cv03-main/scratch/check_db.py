import sqlite3
db = sqlite3.connect('database.db')
cursor = db.cursor()
cursor.execute("PRAGMA table_info(withdrawal_requests)")
columns = cursor.fetchall()
for col in columns:
    print(col)
db.close()
