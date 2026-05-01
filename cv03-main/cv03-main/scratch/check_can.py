import sqlite3
db = sqlite3.connect('database.db')
db.row_factory = sqlite3.Row
cursor = db.cursor()
cursor.execute("SELECT * FROM candidates WHERE student_id=5 AND election_id=5 AND position='Secretary'")
print(cursor.fetchone())
db.close()
