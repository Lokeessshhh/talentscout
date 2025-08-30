"""
Data storage module for TalentScout.
Handles anonymization and secure storage of candidate information.
"""

import json
import hashlib
import os
from datetime import datetime
from typing import Dict, Any, Optional
import streamlit as st

# Constants
DATA_FILE = "candidates_anonymized.jsonl"
SALT = "talentscout_2024_secure_salt"  # In production, use environment variable

def hash_sensitive_data(data: str, salt: str = SALT) -> str:
    """
    Hash sensitive data using SHA-256 with salt.
    
    Args:
        data: The sensitive data to hash
        salt: Salt for additional security
        
    Returns:
        str: Hashed data as hexadecimal string
    """
    if not data:
        return ""
    
    # Combine data with salt and hash
    salted_data = f"{data}{salt}"
    hash_object = hashlib.sha256(salted_data.encode('utf-8'))
    return hash_object.hexdigest()

def anonymize_candidate_data(raw_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Anonymize candidate data by hashing sensitive information.
    
    Args:
        raw_data: Dictionary containing raw candidate data
        
    Returns:
        Dict: Anonymized data dictionary
    """
    anonymized = raw_data.copy()
    
    # Convert full name to initials
    if 'full_name' in anonymized:
        name_parts = anonymized['full_name'].strip().split()
        if name_parts:
            initials = ''.join([part[0].upper() + '.' for part in name_parts if part])
            anonymized['name_initials'] = initials
        del anonymized['full_name']
    
    # Hash email
    if 'email' in anonymized:
        anonymized['email_hash'] = hash_sensitive_data(anonymized['email'])
        del anonymized['email']
    
    # Hash phone number
    if 'phone' in anonymized:
        anonymized['phone_hash'] = hash_sensitive_data(anonymized['phone'])
        del anonymized['phone']
    
    # Add timestamp
    anonymized['timestamp'] = datetime.now().isoformat()
    
    # Add session ID for tracking (non-sensitive)
    anonymized['session_id'] = hash_sensitive_data(f"{datetime.now().isoformat()}{raw_data.get('email', 'anonymous')}")[:16]
    
    return anonymized

def store_candidate_data(anonymized_data: Dict[str, Any]) -> bool:
    """
    Store anonymized candidate data to JSONL file.
    
    Args:
        anonymized_data: Dictionary containing anonymized candidate data
        
    Returns:
        bool: True if storage was successful, False otherwise
    """
    try:
        # Ensure the data directory exists
        os.makedirs(os.path.dirname(DATA_FILE) if os.path.dirname(DATA_FILE) else '.', exist_ok=True)
        
        # Append to JSONL file
        with open(DATA_FILE, 'a', encoding='utf-8') as f:
            json.dump(anonymized_data, f, ensure_ascii=False)
            f.write('\n')
        
        return True
        
    except Exception as e:
        st.error(f"Error storing data: {str(e)}")
        return False

def load_candidate_data() -> list:
    """
    Load all anonymized candidate data from JSONL file.
    
    Returns:
        list: List of dictionaries containing candidate data
    """
    candidates = []
    
    if not os.path.exists(DATA_FILE):
        return candidates
    
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    candidates.append(json.loads(line))
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
    
    return candidates

def get_candidate_statistics() -> Dict[str, Any]:
    """
    Get statistics about stored candidates.
    
    Returns:
        Dict: Dictionary containing various statistics
    """
    candidates = load_candidate_data()
    
    if not candidates:
        return {"total_candidates": 0}
    
    stats = {
        "total_candidates": len(candidates),
        "tech_stack_distribution": {},
        "experience_levels": {"0-2": 0, "3-5": 0, "6-10": 0, "10+": 0},
        "positions_interest": {},
        "locations": {},
        "recent_submissions": 0  # Last 24 hours
    }
    
    # Calculate recent submissions (last 24 hours)
    now = datetime.now()
    for candidate in candidates:
        try:
            submission_time = datetime.fromisoformat(candidate.get('timestamp', ''))
            if (now - submission_time).total_seconds() < 86400:  # 24 hours
                stats["recent_submissions"] += 1
        except:
            pass
        
        # Tech stack distribution
        tech_stack = candidate.get('tech_stack', [])
        for tech in tech_stack:
            tech = tech.strip().lower()
            stats["tech_stack_distribution"][tech] = stats["tech_stack_distribution"].get(tech, 0) + 1
        
        # Experience levels
        years_exp = candidate.get('years_experience', '0')
        try:
            years = float(years_exp)
            if years <= 2:
                stats["experience_levels"]["0-2"] += 1
            elif years <= 5:
                stats["experience_levels"]["3-5"] += 1
            elif years <= 10:
                stats["experience_levels"]["6-10"] += 1
            else:
                stats["experience_levels"]["10+"] += 1
        except:
            pass
        
        # Positions of interest
        positions = candidate.get('desired_positions', '')
        if positions:
            for position in positions.split(','):
                position = position.strip().lower()
                stats["positions_interest"][position] = stats["positions_interest"].get(position, 0) + 1
        
        # Locations
        location = candidate.get('current_location', '').strip().lower()
        if location:
            stats["locations"][location] = stats["locations"].get(location, 0) + 1
    
    return stats

def search_candidates(query: str, field: Optional[str] = None) -> list:
    """
    Search candidates based on query (works on non-sensitive fields only).
    
    Args:
        query: Search query
        field: Specific field to search in (optional)
        
    Returns:
        list: List of matching candidates
    """
    candidates = load_candidate_data()
    query = query.lower().strip()
    
    if not query:
        return candidates
    
    searchable_fields = ['tech_stack', 'desired_positions', 'current_location', 'years_experience']
    matches = []
    
    for candidate in candidates:
        if field and field in searchable_fields:
            # Search in specific field
            field_value = str(candidate.get(field, '')).lower()
            if query in field_value:
                matches.append(candidate)
        else:
            # Search across all searchable fields
            for search_field in searchable_fields:
                field_value = str(candidate.get(search_field, '')).lower()
                if query in field_value:
                    matches.append(candidate)
                    break
    
    return matches

def export_data(format_type: str = "json") -> str:
    """
    Export candidate data in specified format.
    
    Args:
        format_type: Export format ("json" or "csv")
        
    Returns:
        str: Exported data as string
    """
    candidates = load_candidate_data()
    
    if format_type.lower() == "json":
        return json.dumps(candidates, indent=2, ensure_ascii=False)
    
    elif format_type.lower() == "csv":
        if not candidates:
            return ""
        
        # Get all unique keys
        all_keys = set()
        for candidate in candidates:
            all_keys.update(candidate.keys())
        
        # Create CSV header
        csv_lines = [",".join(sorted(all_keys))]
        
        # Add data rows
        for candidate in candidates:
            row = []
            for key in sorted(all_keys):
                value = candidate.get(key, "")
                # Handle lists (like tech_stack)
                if isinstance(value, list):
                    value = ";".join(map(str, value))
                # Escape commas and quotes
                value = str(value).replace('"', '""')
                if "," in value:
                    value = f'"{value}"'
                row.append(value)
            csv_lines.append(",".join(row))
        
        return "\n".join(csv_lines)
    
    else:
        raise ValueError(f"Unsupported export format: {format_type}")

def validate_data_integrity() -> Dict[str, Any]:
    """
    Validate the integrity of stored data.
    
    Returns:
        Dict: Validation results
    """
    candidates = load_candidate_data()
    
    validation_results = {
        "total_records": len(candidates),
        "valid_records": 0,
        "invalid_records": 0,
        "errors": []
    }
    
    required_fields = ['name_initials', 'email_hash', 'timestamp']
    
    for i, candidate in enumerate(candidates):
        is_valid = True
        
        # Check required fields
        for field in required_fields:
            if field not in candidate or not candidate[field]:
                validation_results["errors"].append(f"Record {i+1}: Missing {field}")
                is_valid = False
        
        # Validate timestamp format
        if 'timestamp' in candidate:
            try:
                datetime.fromisoformat(candidate['timestamp'])
            except:
                validation_results["errors"].append(f"Record {i+1}: Invalid timestamp format")
                is_valid = False
        
        # Check hash lengths (SHA-256 should be 64 characters)
        for hash_field in ['email_hash', 'phone_hash']:
            if hash_field in candidate and len(candidate[hash_field]) != 64:
                validation_results["errors"].append(f"Record {i+1}: Invalid {hash_field} length")
                is_valid = False
        
        if is_valid:
            validation_results["valid_records"] += 1
        else:
            validation_results["invalid_records"] += 1
    
    return validation_results

def cleanup_old_data(days_old: int = 90) -> int:
    """
    Clean up data older than specified days.
    
    Args:
        days_old: Number of days after which data is considered old
        
    Returns:
        int: Number of records removed
    """
    candidates = load_candidate_data()
    
    if not candidates:
        return 0
    
    cutoff_date = datetime.now() - timedelta(days=days_old)
    kept_candidates = []
    removed_count = 0
    
    for candidate in candidates:
        try:
            timestamp = datetime.fromisoformat(candidate.get('timestamp', ''))
            if timestamp > cutoff_date:
                kept_candidates.append(candidate)
            else:
                removed_count += 1
        except:
            # Keep records with invalid timestamps to avoid data loss
            kept_candidates.append(candidate)
    
    if removed_count > 0:
        # Rewrite the file with only kept candidates
        try:
            with open(DATA_FILE, 'w', encoding='utf-8') as f:
                for candidate in kept_candidates:
                    json.dump(candidate, f, ensure_ascii=False)
                    f.write('\n')
        except Exception as e:
            st.error(f"Error during cleanup: {str(e)}")
            return 0
    
    return removed_count

# For development and testing
def generate_sample_data(count: int = 5) -> None:
    """
    Generate sample anonymized data for testing.
    
    Args:
        count: Number of sample records to generate
    """
    sample_tech_stacks = [
        ["Python", "Django", "PostgreSQL", "React"],
        ["JavaScript", "Node.js", "MongoDB", "Vue.js"],
        ["Java", "Spring Boot", "MySQL", "Angular"],
        ["C#", ".NET", "SQL Server", "Blazor"],
        ["Go", "Gin", "Redis", "React"],
    ]
    
    sample_positions = [
        "Software Engineer", "Full Stack Developer", "Backend Developer",
        "Frontend Developer", "DevOps Engineer"
    ]
    
    sample_locations = [
        "San Francisco, CA", "New York, NY", "Austin, TX",
        "Seattle, WA", "Remote"
    ]
    
    for i in range(count):
        sample_data = {
            "name_initials": f"J.D.",
            "email_hash": hash_sensitive_data(f"sample{i}@example.com"),
            "phone_hash": hash_sensitive_data(f"555-000-{1000+i}"),
            "years_experience": str(i + 2),
            "desired_positions": sample_positions[i % len(sample_positions)],
            "current_location": sample_locations[i % len(sample_locations)],
            "tech_stack": sample_tech_stacks[i % len(sample_tech_stacks)],
            "questions_generated": len(sample_tech_stacks[i % len(sample_tech_stacks)]),
            "timestamp": datetime.now().isoformat(),
            "session_id": hash_sensitive_data(f"sample_session_{i}")[:16]
        }
        
        store_candidate_data(sample_data)