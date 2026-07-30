import sqlite3
conn = sqlite3.connect(r'd:\ApplyPilot\backend\data\placementflow.db')
cur = conn.cursor()
cur.execute("SELECT length(resume_text), resume_path FROM students WHERE full_name = 'Parth Thakkar'")
row = cur.fetchone()
print(f"resume_text length: {row[0]}")
print(f"resume_path: {row[1]}")
conn.close()
