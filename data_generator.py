"""
Sample Data Generator for Employee Tracker
Generates realistic employee data for testing and analysis
"""

import mysql.connector
from mysql.connector import Error
import random
from datetime import datetime, timedelta
from db_config import DB_CONFIG
from db_utils import ensure_schema

# Sample data pools
FIRST_NAMES = [
    'James', 'Mary', 'John', 'Patricia', 'Robert', 'Jennifer', 'Michael', 'Linda',
    'William', 'Barbara', 'David', 'Elizabeth', 'Richard', 'Susan', 'Joseph', 'Jessica',
    'Thomas', 'Sarah', 'Charles', 'Karen', 'Christopher', 'Nancy', 'Daniel', 'Lisa',
    'Matthew', 'Betty', 'Anthony', 'Margaret', 'Mark', 'Sandra', 'Donald', 'Ashley',
    'Steven', 'Kimberly', 'Paul', 'Emily', 'Andrew', 'Donna', 'Joshua', 'Michelle'
]

LAST_NAMES = [
    'Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis',
    'Rodriguez', 'Martinez', 'Hernandez', 'Lopez', 'Gonzalez', 'Wilson', 'Anderson',
    'Thomas', 'Taylor', 'Moore', 'Jackson', 'Martin', 'Lee', 'Perez', 'Thompson',
    'White', 'Harris', 'Sanchez', 'Clark', 'Ramirez', 'Lewis', 'Robinson'
]

DEPARTMENTS = [
    'Human Resources', 'Research & Development', 'Sales', 'Marketing',
    'IT', 'Finance', 'Operations', 'Customer Service'
]

JOB_ROLES = {
    'Human Resources': ['HR Manager', 'HR Specialist', 'Recruiter', 'HR Coordinator'],
    'Research & Development': ['Research Scientist', 'Lab Technician', 'R&D Manager', 'Research Analyst'],
    'Sales': ['Sales Executive', 'Sales Manager', 'Account Manager', 'Sales Representative'],
    'Marketing': ['Marketing Manager', 'Marketing Analyst', 'Content Specialist', 'Brand Manager'],
    'IT': ['Software Engineer', 'System Administrator', 'IT Manager', 'Data Analyst', 'DevOps Engineer'],
    'Finance': ['Financial Analyst', 'Accountant', 'Finance Manager', 'Auditor'],
    'Operations': ['Operations Manager', 'Operations Analyst', 'Logistics Coordinator', 'Quality Analyst'],
    'Customer Service': ['Customer Service Rep', 'Support Manager', 'Technical Support', 'Client Success Manager']
}

SALARY_RANGES = {
    1: (35000, 50000),
    2: (50000, 70000),
    3: (70000, 100000),
    4: (100000, 150000),
    5: (150000, 250000)
}


def generate_email(first_name, last_name, domain="company.com"):
    """Generate unique email address"""
    return f"{first_name.lower()}.{last_name.lower()}{random.randint(1, 999)}@{domain}"


def generate_phone():
    """Generate random US phone number"""
    return f"+1-{random.randint(200, 999)}-{random.randint(100, 999)}-{random.randint(1000, 9999)}"


def generate_date_of_birth():
    """Generate DOB for employees aged 22-65"""
    today = datetime.now()
    age = random.randint(22, 65)
    days_offset = random.randint(0, 365)
    dob = today - timedelta(days=(age * 365 + days_offset))
    return dob.date()


def generate_hire_date():
    """Generate hire date within last 20 years"""
    today = datetime.now()
    years_ago = random.randint(0, 20)
    days_offset = random.randint(0, 365)
    hire_date = today - timedelta(days=(years_ago * 365 + days_offset))
    return hire_date.date()


def create_connection():
    """Create database connection"""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        if connection.is_connected():
            print("Successfully connected to MySQL database")
            return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None


def generate_employee_data(num_employees=500):
    """Generate and insert employee data"""
    connection = create_connection()
    if not connection:
        return
    # Ensure schema exists before inserting
    ensure_schema(connection)
    
    cursor = connection.cursor()
    
    employees_inserted = 0
    
    print(f"\nGenerating {num_employees} employees...")
    
    for i in range(num_employees):
        try:
            first_name = random.choice(FIRST_NAMES)
            last_name = random.choice(LAST_NAMES)
            email = generate_email(first_name, last_name)
            phone = generate_phone()
            dob = generate_date_of_birth()
            gender = random.choice(['Male', 'Female', 'Other'])
            marital_status = random.choice(['Single', 'Married', 'Divorced', 'Widowed'])
            education = random.choice(['High School', 'Bachelor', 'Master', 'PhD'])
            department = random.choice(DEPARTMENTS)
            job_role = random.choice(JOB_ROLES[department])
            job_level = random.randint(1, 5)
            hire_date = generate_hire_date()
            years_at_company = (datetime.now().date() - hire_date).days // 365
            years_in_role = random.randint(0, min(years_at_company, 10))
            years_since_promotion = random.randint(0, min(years_at_company, 5))
            distance_from_home = random.randint(1, 50)
            business_travel = random.choice(['Non-Travel', 'Travel_Rarely', 'Travel_Frequently'])
            
            # Satisfaction scores (1-4)
            work_life_balance = random.randint(1, 4)
            environment_satisfaction = random.randint(1, 4)
            job_satisfaction = random.randint(1, 4)
            relationship_satisfaction = random.randint(1, 4)
            
            over_time = random.choice(['Yes', 'No'])
            
            # Attrition correlation with factors
            attrition_probability = 0.1  # Base 10%
            if distance_from_home > 20:
                attrition_probability += 0.1
            if over_time == 'Yes':
                attrition_probability += 0.1
            if job_satisfaction < 2:
                attrition_probability += 0.15
            if work_life_balance < 2:
                attrition_probability += 0.1
            if years_at_company < 2:
                attrition_probability += 0.05
            
            attrition = 'Yes' if random.random() < attrition_probability else 'No'
            attrition_date = None
            if attrition == 'Yes':
                days_after_hire = random.randint(180, years_at_company * 365 if years_at_company > 0 else 365)
                attrition_date = hire_date + timedelta(days=days_after_hire)
            
            status = 'Inactive' if attrition == 'Yes' else random.choice(['Active', 'Active', 'Active', 'On Leave'])
            
            # Insert employee demographics
            demographics_query = """
            INSERT INTO employee_demographics (
                first_name, last_name, email, phone, date_of_birth, gender, marital_status,
                education_level, department, job_role, job_level, hire_date, years_at_company,
                years_in_current_role, years_since_last_promotion, distance_from_home,
                business_travel, work_life_balance, environment_satisfaction, job_satisfaction,
                relationship_satisfaction, over_time, attrition, attrition_date, status
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            cursor.execute(demographics_query, (
                first_name, last_name, email, phone, dob, gender, marital_status,
                education, department, job_role, job_level, hire_date, years_at_company,
                years_in_role, years_since_promotion, distance_from_home,
                business_travel, work_life_balance, environment_satisfaction, job_satisfaction,
                relationship_satisfaction, over_time, attrition, attrition_date, status
            ))
            
            employee_id = cursor.lastrowid
            
            # Generate salary history
            base_salary = random.randint(*SALARY_RANGES[job_level])
            hourly_rate = round(base_salary / 2080, 2)
            monthly_income = round(base_salary / 12, 2)
            daily_rate = round(base_salary / 260, 2)
            stock_option = random.randint(0, 3)
            
            salary_query = """
            INSERT INTO salary_history (
                employee_id, effective_date, base_salary, hourly_rate, monthly_income,
                daily_rate, stock_option_level, total_compensation, pay_grade
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            total_compensation = base_salary + (stock_option * 5000)
            pay_grade = f"G{job_level}"
            
            cursor.execute(salary_query, (
                employee_id, hire_date, base_salary, hourly_rate, monthly_income,
                daily_rate, stock_option, total_compensation, pay_grade
            ))
            
            # Generate performance ratings (1-3 reviews per employee)
            num_reviews = random.randint(1, min(3, years_at_company + 1))
            for j in range(num_reviews):
                review_date = hire_date + timedelta(days=365 * (j + 1))
                if review_date > datetime.now().date():
                    continue
                
                performance_query = """
                INSERT INTO performance_ratings (
                    employee_id, review_date, overall_rating, job_knowledge, work_quality,
                    productivity, communication, teamwork, initiative, dependability,
                    training_times_last_year, training_hours, goals_set, goals_achieved,
                    promotion_recommendation, salary_increase_recommendation, status
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                overall = random.randint(1, 5)
                
                cursor.execute(performance_query, (
                    employee_id, review_date, overall,
                    random.randint(1, 5), random.randint(1, 5), random.randint(1, 5),
                    random.randint(1, 5), random.randint(1, 5), random.randint(1, 5),
                    random.randint(1, 5), random.randint(0, 5), random.randint(0, 40),
                    random.randint(3, 10), random.randint(1, 10),
                    random.choice(['Yes', 'No', 'Maybe']),
                    random.choice(['Yes', 'No', 'Maybe']),
                    'Approved'
                ))
            
            employees_inserted += 1
            
            if employees_inserted % 100 == 0:
                print(f"  Inserted {employees_inserted} employees...")
                connection.commit()
                
        except Error as e:
            print(f"Error inserting employee {i}: {e}")
            continue
    
    connection.commit()
    print(f"\n✓ Successfully inserted {employees_inserted} employees with salary and performance data")
    
    cursor.close()
    connection.close()


if __name__ == "__main__":
    print("=" * 60)
    print("EMPLOYEE DATA GENERATOR")
    print("=" * 60)
    
    num = int(input("Enter number of employees to generate (default 500): ") or 500)
    generate_employee_data(num)