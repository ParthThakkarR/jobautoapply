import sqlite3

conn = sqlite3.connect(r'd:\ApplyPilot\backend\data\placementflow.db')
conn.row_factory = sqlite3.Row
cur = conn.cursor()

cur.execute('''
    SELECT a.id, a.status, j.title, j.company, j.match_score, a.cover_letter, a.tailored_resume
    FROM applications a
    JOIN jobs j ON a.job_id = j.id
    ORDER BY j.match_score DESC
''')
rows = cur.fetchall()

print(f"=== {len(rows)} TAILORED APPLICATIONS ===\n")

for i, r in enumerate(rows, 1):
    d = dict(r)
    print(f"[{i}] {d['company']} - {d['title']} (Match: {d['match_score']}%) [{d['status']}]")

print("\n" + "="*80)
print("FULL TAILORED RESUME (Top Match)")
print("="*80)
if rows:
    top = dict(rows[0])
    print(f"Company: {top['company']}")
    print(f"Role: {top['title']}")
    print(f"Match Score: {top['match_score']}%")
    print(f"\n--- COVER LETTER ---\n")
    print(top.get('cover_letter') or '(none)')
    print(f"\n--- TAILORED RESUME ---\n")
    print(top.get('tailored_resume') or '(none)')

conn.close()
