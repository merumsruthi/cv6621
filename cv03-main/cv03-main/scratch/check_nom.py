import sqlite3
db = sqlite3.connect('database.db')
db.row_factory = sqlite3.Row
cursor = db.cursor()
cursor.execute("SELECT * FROM nominations WHERE id=7")
print(dict(cursor.fetchone()))
db.close()
