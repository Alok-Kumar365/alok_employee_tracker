-- =====================================================
-- EMPLOYEE RETENTION & PERFORMANCE TRACKER DATABASE
-- =====================================================

-- Create Database
CREATE DATABASE IF NOT EXISTS employee_tracker;
USE employee_tracker;

-- =====================================================
-- TABLE 1: EMPLOYEE DEMOGRAPHICS
-- =====================================================
DROP TABLE IF EXISTS employee_demographics;
CREATE TABLE employee_demographics (
    employee_id INT PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE,
    phone VARCHAR(20),
    date_of_birth DATE,
    gender ENUM('Male', 'Female', 'Other'),
    marital_status ENUM('Single', 'Married', 'Divorced', 'Widowed'),
    education_level ENUM('High School', 'Bachelor', 'Master', 'PhD'),
    department VARCHAR(50),
    job_role VARCHAR(100),
    job_level INT CHECK (job_level BETWEEN 1 AND 5),
    hire_date DATE NOT NULL,
    years_at_company INT,
    years_in_current_role INT,
    years_since_last_promotion INT,
    distance_from_home INT COMMENT 'Distance in miles',
    business_travel ENUM('Non-Travel', 'Travel_Rarely', 'Travel_Frequently'),
    work_life_balance INT CHECK (work_life_balance BETWEEN 1 AND 4),
    environment_satisfaction INT CHECK (environment_satisfaction BETWEEN 1 AND 4),
    job_satisfaction INT CHECK (job_satisfaction BETWEEN 1 AND 4),
    relationship_satisfaction INT CHECK (relationship_satisfaction BETWEEN 1 AND 4),
    over_time ENUM('Yes', 'No'),
    attrition ENUM('Yes', 'No') DEFAULT 'No',
    attrition_date DATE NULL,
    status ENUM('Active', 'Inactive', 'On Leave') DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_department (department),
    INDEX idx_attrition (attrition),
    INDEX idx_hire_date (hire_date)
);

-- =====================================================
-- TABLE 2: SALARY HISTORY
-- =====================================================
DROP TABLE IF EXISTS salary_history;
CREATE TABLE salary_history (
    salary_id INT PRIMARY KEY AUTO_INCREMENT,
    employee_id INT NOT NULL,
    effective_date DATE NOT NULL,
    end_date DATE,
    base_salary DECIMAL(12, 2) NOT NULL,
    hourly_rate DECIMAL(8, 2),
    monthly_income DECIMAL(12, 2),
    daily_rate DECIMAL(8, 2),
    salary_hike_percent DECIMAL(5, 2) DEFAULT 0,
    stock_option_level INT CHECK (stock_option_level BETWEEN 0 AND 3),
    bonus_amount DECIMAL(12, 2) DEFAULT 0,
    bonus_type ENUM('Annual', 'Performance', 'Signing', 'Retention', 'Spot'),
    total_compensation DECIMAL(15, 2),
    pay_grade VARCHAR(10),
    currency VARCHAR(3) DEFAULT 'USD',
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (employee_id) REFERENCES employee_demographics(employee_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    INDEX idx_employee_salary (employee_id),
    INDEX idx_effective_date (effective_date)
);

-- =====================================================
-- TABLE 3: PERFORMANCE RATINGS
-- =====================================================
DROP TABLE IF EXISTS performance_ratings;
CREATE TABLE performance_ratings (
    rating_id INT PRIMARY KEY AUTO_INCREMENT,
    employee_id INT NOT NULL,
    review_date DATE NOT NULL,
    review_period_start DATE,
    review_period_end DATE,
    reviewer_id INT,
    reviewer_name VARCHAR(100),
    
    -- Performance Metrics (Scale 1-5)
    overall_rating INT CHECK (overall_rating BETWEEN 1 AND 5),
    job_knowledge INT CHECK (job_knowledge BETWEEN 1 AND 5),
    work_quality INT CHECK (work_quality BETWEEN 1 AND 5),
    productivity INT CHECK (productivity BETWEEN 1 AND 5),
    communication INT CHECK (communication BETWEEN 1 AND 5),
    teamwork INT CHECK (teamwork BETWEEN 1 AND 5),
    initiative INT CHECK (initiative BETWEEN 1 AND 5),
    dependability INT CHECK (dependability BETWEEN 1 AND 5),
    leadership INT CHECK (leadership BETWEEN 1 AND 5),
    
    -- Training Metrics
    training_times_last_year INT DEFAULT 0,
    training_hours INT DEFAULT 0,
    certifications_earned INT DEFAULT 0,
    
    -- Goals and Achievements
    goals_set INT DEFAULT 0,
    goals_achieved INT DEFAULT 0,
    goal_achievement_rate DECIMAL(5, 2),
    
    -- Feedback
    strengths TEXT,
    areas_for_improvement TEXT,
    manager_comments TEXT,
    employee_comments TEXT,
    
    -- Recommendation
    promotion_recommendation ENUM('Yes', 'No', 'Maybe'),
    salary_increase_recommendation ENUM('Yes', 'No', 'Maybe'),
    recommended_increase_percent DECIMAL(5, 2),
    
    -- Status
    status ENUM('Draft', 'Submitted', 'Approved', 'Acknowledged'),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    FOREIGN KEY (employee_id) REFERENCES employee_demographics(employee_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    INDEX idx_employee_rating (employee_id),
    INDEX idx_review_date (review_date),
    INDEX idx_overall_rating (overall_rating)
);

-- =====================================================
-- TABLE 4: DEPARTMENTS (Reference Table)
-- =====================================================
DROP TABLE IF EXISTS departments;
CREATE TABLE departments (
    department_id INT PRIMARY KEY AUTO_INCREMENT,
    department_name VARCHAR(50) UNIQUE NOT NULL,
    department_head_id INT,
    budget DECIMAL(15, 2),
    location VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert Departments
INSERT INTO departments (department_name, budget, location) VALUES
('Human Resources', 500000, 'Building A'),
('Research & Development', 2000000, 'Building B'),
('Sales', 1500000, 'Building A'),
('Marketing', 800000, 'Building C'),
('IT', 1200000, 'Building B'),
('Finance', 600000, 'Building A'),
('Operations', 900000, 'Building D'),
('Customer Service', 400000, 'Building C');

-- =====================================================
-- STORED PROCEDURES
-- =====================================================

-- Procedure: Add New Employee
DELIMITER //
CREATE PROCEDURE sp_add_employee(
    IN p_first_name VARCHAR(50),
    IN p_last_name VARCHAR(50),
    IN p_email VARCHAR(100),
    IN p_department VARCHAR(50),
    IN p_job_role VARCHAR(100),
    IN p_hire_date DATE,
    IN p_base_salary DECIMAL(12, 2)
)
BEGIN
    DECLARE new_emp_id INT;
    
    -- Insert into demographics
    INSERT INTO employee_demographics (
        first_name, last_name, email, department, job_role, hire_date, years_at_company
    ) VALUES (
        p_first_name, p_last_name, p_email, p_department, p_job_role, p_hire_date, 0
    );
    
    SET new_emp_id = LAST_INSERT_ID();
    
    -- Insert initial salary
    INSERT INTO salary_history (
        employee_id, effective_date, base_salary, monthly_income
    ) VALUES (
        new_emp_id, p_hire_date, p_base_salary, p_base_salary / 12
    );
    
    SELECT new_emp_id AS employee_id, 'Employee added successfully' AS message;
END //
DELIMITER ;

-- Procedure: Record Performance Review
DELIMITER //
CREATE PROCEDURE sp_add_performance_review(
    IN p_employee_id INT,
    IN p_review_date DATE,
    IN p_overall_rating INT,
    IN p_reviewer_name VARCHAR(100),
    IN p_comments TEXT
)
BEGIN
    INSERT INTO performance_ratings (
        employee_id, review_date, overall_rating, reviewer_name, manager_comments, status
    ) VALUES (
        p_employee_id, p_review_date, p_overall_rating, p_reviewer_name, p_comments, 'Submitted'
    );
    
    SELECT 'Performance review added successfully' AS message;
END //
DELIMITER ;

-- Procedure: Process Salary Increase
DELIMITER //
CREATE PROCEDURE sp_process_salary_increase(
    IN p_employee_id INT,
    IN p_increase_percent DECIMAL(5, 2),
    IN p_effective_date DATE
)
BEGIN
    DECLARE current_salary DECIMAL(12, 2);
    DECLARE new_salary DECIMAL(12, 2);
    
    -- Get current salary
    SELECT base_salary INTO current_salary
    FROM salary_history
    WHERE employee_id = p_employee_id AND end_date IS NULL
    ORDER BY effective_date DESC LIMIT 1;
    
    -- Calculate new salary
    SET new_salary = current_salary * (1 + p_increase_percent / 100);
    
    -- Update end date of current salary record
    UPDATE salary_history
    SET end_date = DATE_SUB(p_effective_date, INTERVAL 1 DAY)
    WHERE employee_id = p_employee_id AND end_date IS NULL;
    
    -- Insert new salary record
    INSERT INTO salary_history (
        employee_id, effective_date, base_salary, salary_hike_percent, monthly_income
    ) VALUES (
        p_employee_id, p_effective_date, new_salary, p_increase_percent, new_salary / 12
    );
    
    SELECT 
        current_salary AS old_salary,
        new_salary AS new_salary,
        p_increase_percent AS increase_percent,
        'Salary updated successfully' AS message;
END //
DELIMITER ;

-- =====================================================
-- VIEWS FOR REPORTING
-- =====================================================

-- View: Employee Summary
CREATE OR REPLACE VIEW vw_employee_summary AS
SELECT 
    ed.employee_id,
    CONCAT(ed.first_name, ' ', ed.last_name) AS full_name,
    ed.department,
    ed.job_role,
    ed.job_level,
    ed.hire_date,
    ed.years_at_company,
    ed.distance_from_home,
    ed.attrition,
    sh.base_salary AS current_salary,
    pr.overall_rating AS latest_rating
FROM employee_demographics ed
LEFT JOIN (
    SELECT employee_id, base_salary
    FROM salary_history
    WHERE end_date IS NULL
) sh ON ed.employee_id = sh.employee_id
LEFT JOIN (
    SELECT employee_id, overall_rating,
           ROW_NUMBER() OVER (PARTITION BY employee_id ORDER BY review_date DESC) as rn
    FROM performance_ratings
) pr ON ed.employee_id = pr.employee_id AND pr.rn = 1;

-- View: Attrition Analysis
CREATE OR REPLACE VIEW vw_attrition_analysis AS
SELECT 
    department,
    COUNT(*) AS total_employees,
    SUM(CASE WHEN attrition = 'Yes' THEN 1 ELSE 0 END) AS attrition_count,
    ROUND(SUM(CASE WHEN attrition = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS attrition_rate,
    AVG(distance_from_home) AS avg_distance_from_home,
    AVG(years_at_company) AS avg_tenure
FROM employee_demographics
GROUP BY department;

-- View: Salary Analytics
CREATE OR REPLACE VIEW vw_salary_analytics AS
SELECT 
    ed.department,
    ed.job_role,
    COUNT(*) AS employee_count,
    MIN(sh.base_salary) AS min_salary,
    MAX(sh.base_salary) AS max_salary,
    AVG(sh.base_salary) AS avg_salary,
    STDDEV(sh.base_salary) AS salary_stddev
FROM employee_demographics ed
JOIN salary_history sh ON ed.employee_id = sh.employee_id
WHERE sh.end_date IS NULL
GROUP BY ed.department, ed.job_role;

-- =====================================================
-- TRIGGERS
-- =====================================================

-- Trigger: Update years_at_company
DELIMITER //
CREATE TRIGGER trg_update_tenure
BEFORE UPDATE ON employee_demographics
FOR EACH ROW
BEGIN
    SET NEW.years_at_company = TIMESTAMPDIFF(YEAR, NEW.hire_date, CURDATE());
END //
DELIMITER ;

-- Trigger: Calculate goal achievement rate
DELIMITER //
CREATE TRIGGER trg_calc_goal_rate
BEFORE INSERT ON performance_ratings
FOR EACH ROW
BEGIN
    IF NEW.goals_set > 0 THEN
        SET NEW.goal_achievement_rate = (NEW.goals_achieved * 100.0) / NEW.goals_set;
    ELSE
        SET NEW.goal_achievement_rate = 0;
    END IF;
END //
DELIMITER ;

SELECT 'Database setup completed successfully!' AS Status;