# check_db.py - Simple database checker

import sqlite3
import json
import os

print("=" * 60)
print("🔍 DATABASE CHECKER FOR SKILL-MATCHING PLATFORM")
print("=" * 60)

# Check if database file exists
if not os.path.exists('database.db'):
    print("❌ database.db file not found!")
    print("   Make sure you're in the right folder and have run the app at least once.")
    exit()

# Connect to database
try:
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    print("✅ Connected to database successfully!")
except Exception as e:
    print(f"❌ Error connecting to database: {e}")
    exit()

# Check tables
print("\n📋 TABLES IN DATABASE:")
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()

if not tables:
    print("   No tables found. Database might be empty.")
else:
    for table in tables:
        print(f"   → {table['name']}")

# Check CANDIDATES table
print("\n" + "=" * 60)
print("👤 CANDIDATES:")
print("=" * 60)

try:
    cursor.execute("SELECT * FROM candidates")
    candidates = cursor.fetchall()
    
    if not candidates:
        print("   📭 No candidates found in database.")
        print("   Go to http://127.0.0.1:5000/candidate to add one!")
    else:
        print(f"   Found {len(candidates)} candidate(s):")
        print()
        for c in candidates:
            print(f"   ┌─────────────────────────────────")
            print(f"   │ ID: {c['id']}")
            print(f"   │ Name: {c['name']}")
            # Parse skills from JSON
            skills = json.loads(c['skills'])
            print(f"   │ Skills: {', '.join(skills)}")
            print(f"   │ Experience: {c['experience_level']}")
            print(f"   │ CGPA: {c['cgpa']}")
            print(f"   │ Created: {c['created_at']}")
            print(f"   └─────────────────────────────────")
            print()
except Exception as e:
    print(f"   ❌ Error reading candidates: {e}")
    print("   Table might not exist yet. Add a candidate first!")

# Check PROJECTS table
print("\n" + "=" * 60)
print("📋 PROJECTS:")
print("=" * 60)

try:
    cursor.execute("SELECT * FROM projects")
    projects = cursor.fetchall()
    
    if not projects:
        print("   📭 No projects found in database.")
        print("   Go to http://127.0.0.1:5000/project to add one!")
    else:
        print(f"   Found {len(projects)} project(s):")
        print()
        for p in projects:
            print(f"   ┌─────────────────────────────────")
            print(f"   │ ID: {p['id']}")
            print(f"   │ Name: {p['name']}")
            # Parse skills and weights from JSON
            skills = json.loads(p['required_skills'])
            weights = json.loads(p['skill_weights'])
            print(f"   │ Requirements:")
            for skill, weight in zip(skills, weights):
                print(f"   │   • {skill} (weight: {weight})")
            print(f"   │ Created: {p['created_at']}")
            print(f"   └─────────────────────────────────")
            print()
except Exception as e:
    print(f"   ❌ Error reading projects: {e}")
    print("   Table might not exist yet. Add a project first!")

# Summary
print("\n" + "=" * 60)
print("📊 SUMMARY")
print("=" * 60)

try:
    cursor.execute("SELECT COUNT(*) as count FROM candidates")
    candidate_count = cursor.fetchone()['count']
    
    cursor.execute("SELECT COUNT(*) as count FROM projects")
    project_count = cursor.fetchone()['count']
    
    print(f"   Total Candidates: {candidate_count}")
    print(f"   Total Projects: {project_count}")
    
    if candidate_count > 0 and project_count > 0:
        print("\n   ✅ Ready to calculate matches!")
        print("   Go to http://127.0.0.1:5000/match")
    elif candidate_count == 0:
        print("\n   ⚠️  Add some candidates first!")
    elif project_count == 0:
        print("\n   ⚠️  Add some projects first!")
        
except Exception as e:
    print(f"   ❌ Error getting counts: {e}")

conn.close()
print("\n" + "=" * 60)
print("✅ Database check complete!")
print("=" * 60)

input("\nPress Enter to exit...")