# app.py - Main Flask Application
# This file handles all backend logic, database operations, and API endpoints

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import sqlite3
import json
from datetime import datetime

# Initialize Flask app
# Flask will look for templates in 'templates' folder and static files in 'static' folder
app = Flask(__name__)
CORS(app)  # This allows your frontend to communicate with backend

# Database file name
DATABASE = 'database.db'

def get_db_connection():
    """Create a connection to the SQLite database"""
    conn = sqlite3.connect(DATABASE)
    # This allows us to access columns by name (like row['name'])
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    """Create tables if they don't exist"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create candidates table
    # SQL command to create a table for storing candidate information
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            skills TEXT NOT NULL,  -- Will store JSON like '["Python", "SQL"]'
            experience_level TEXT NOT NULL,
            cgpa REAL NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create projects table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            required_skills TEXT NOT NULL,  -- JSON array of skills
            skill_weights TEXT NOT NULL,     -- JSON array of weights
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✅ Database initialized successfully!")

# Initialize database when app starts
init_database()

# 📌 Routes for serving HTML pages
# These will render our frontend pages

@app.route('/')
def index():
    """Render the landing page"""
    return render_template('index.html')

@app.route('/candidate')
def candidate():
    """Render the candidate dashboard"""
    return render_template('candidate.html')

@app.route('/project')
def project():
    """Render the project dashboard"""
    return render_template('project.html')

@app.route('/match')
def match():
    """Render the match results page"""
    return render_template('match.html')

# 📌 API Endpoints for data operations

@app.route('/api/add_candidate', methods=['POST'])
def add_candidate():
    """
    API endpoint to add a new candidate
    Expects JSON: {name, skills, experience_level, cgpa}
    """
    try:
        # Get data from request
        data = request.json
        
        # Validate required fields
        required_fields = ['name', 'skills', 'experience_level', 'cgpa']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing field: {field}'}), 400
        
        # Connect to database
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Insert candidate data
        # Note: skills is stored as JSON string
        cursor.execute('''
            INSERT INTO candidates (name, skills, experience_level, cgpa)
            VALUES (?, ?, ?, ?)
        ''', (
            data['name'],
            json.dumps(data['skills']),  # Convert Python list to JSON string
            data['experience_level'],
            float(data['cgpa'])
        ))
        
        conn.commit()
        candidate_id = cursor.lastrowid
        conn.close()
        
        return jsonify({
            'message': 'Candidate added successfully',
            'id': candidate_id
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/add_project', methods=['POST'])
def add_project():
    """
    API endpoint to add a new project
    Expects JSON: {name, required_skills, skill_weights}
    """
    try:
        data = request.json
        
        # Validate required fields
        required_fields = ['name', 'required_skills', 'skill_weights']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing field: {field}'}), 400
        
        # Validate that skills and weights have same length
        if len(data['required_skills']) != len(data['skill_weights']):
            return jsonify({'error': 'Skills and weights must have same length'}), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO projects (name, required_skills, skill_weights)
            VALUES (?, ?, ?)
        ''', (
            data['name'],
            json.dumps(data['required_skills']),
            json.dumps(data['skill_weights'])
        ))
        
        conn.commit()
        project_id = cursor.lastrowid
        conn.close()
        
        return jsonify({
            'message': 'Project added successfully',
            'id': project_id
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def calculate_match_score(candidate_skills, required_skills, skill_weights):
    """
    Core matching algorithm - FAIRNESS-AWARE
    Only uses skills data, no demographic information
    
    Args:
        candidate_skills: List of skills candidate has
        required_skills: List of skills project needs
        skill_weights: List of weights for each required skill
    
    Returns:
        Dictionary with match score and breakdown
    """
    
    total_weight = sum(skill_weights)
    weighted_score = 0
    breakdown = []
    
    # Calculate match for each required skill
    for i, skill in enumerate(required_skills):
        weight = skill_weights[i]
        
        # Check if candidate has this skill (case-insensitive)
        skill_match = skill.lower() in [s.lower() for s in candidate_skills]
        
        if skill_match:
            weighted_score += weight
            status = "✅ Matched"
        else:
            status = "❌ Missing"
        
        # Create explanation for this skill
        breakdown.append({
            'skill': skill,
            'weight': weight,
            'matched': skill_match,
            'status': status
        })
    
    # Calculate final percentage
    match_percentage = (weighted_score / total_weight) * 100 if total_weight > 0 else 0
    
    # Generate reasoning text
    matched_skills = [b['skill'] for b in breakdown if b['matched']]
    missing_skills = [b['skill'] for b in breakdown if not b['matched']]
    
    reasoning = f"Candidate matches {len(matched_skills)} out of {len(required_skills)} required skills. "
    if matched_skills:
        reasoning += f"Matched: {', '.join(matched_skills)}. "
    if missing_skills:
        reasoning += f"Missing: {', '.join(missing_skills)}."
    
    return {
        'match_percentage': round(match_percentage, 2),
        'weighted_score': weighted_score,
        'total_weight': total_weight,
        'breakdown': breakdown,
        'reasoning': reasoning,
        'fairness_note': "This score is based purely on skills and qualifications, with no demographic factors considered."
    }

@app.route('/api/calculate_match', methods=['POST'])
def calculate_match():
    """
    API endpoint to calculate match between a candidate and project
    Expects JSON: {candidate_id, project_id}
    """
    try:
        data = request.json
        candidate_id = data.get('candidate_id')
        project_id = data.get('project_id')
        
        if not candidate_id or not project_id:
            return jsonify({'error': 'Missing candidate_id or project_id'}), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Fetch candidate data
        cursor.execute('SELECT * FROM candidates WHERE id = ?', (candidate_id,))
        candidate = cursor.fetchone()
        
        # Fetch project data
        cursor.execute('SELECT * FROM projects WHERE id = ?', (project_id,))
        project = cursor.fetchone()
        
        conn.close()
        
        if not candidate or not project:
            return jsonify({'error': 'Candidate or Project not found'}), 404
        
        # Parse JSON data
        candidate_skills = json.loads(candidate['skills'])
        required_skills = json.loads(project['required_skills'])
        skill_weights = json.loads(project['skill_weights'])
        
        # Calculate match
        match_result = calculate_match_score(
            candidate_skills, 
            required_skills, 
            skill_weights
        )
        
        # Add candidate and project info to response
        match_result['candidate_name'] = candidate['name']
        match_result['project_name'] = project['name']
        match_result['candidate_experience'] = candidate['experience_level']
        match_result['candidate_cgpa'] = candidate['cgpa']
        
        return jsonify(match_result), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/get_candidates', methods=['GET'])
def get_candidates():
    """Get all candidates for dropdown selection"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id, name FROM candidates ORDER BY created_at DESC')
        candidates = cursor.fetchall()
        conn.close()
        
        return jsonify([dict(c) for c in candidates]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/get_projects', methods=['GET'])
def get_projects():
    """Get all projects for dropdown selection"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id, name FROM projects ORDER BY created_at DESC')
        projects = cursor.fetchall()
        conn.close()
        
        return jsonify([dict(p) for p in projects]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Run the Flask development server
    app.run(debug=True, port=5000)