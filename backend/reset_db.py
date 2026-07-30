import sqlite3
conn = sqlite3.connect(r'd:\ApplyPilot\backend\data\placementflow.db')
conn.execute("DELETE FROM applications")
conn.execute("DELETE FROM jobs")
conn.execute("DELETE FROM agent_logs")
conn.execute("UPDATE goals SET loop_count = 0, status = 'active'")
conn.commit()
conn.close()
print("Database reset successfully.")
