import logging
from datetime import datetime, timezone, timedelta
from app.db.mongodb import get_collection, get_database
from app.auth.jwt import get_password_hash
from app.schemas.user import UserRole
from app.ai.health_engine import health_engine
from app.ai.contribution_engine import contribution_engine

logger = logging.getLogger(__name__)

async def seed_database(force_refresh: bool = False):
    """
    Seeds production-quality realistic demo data for College CSE/AIML Department.
    Preserves all existing sample accounts, login credentials, and roles.
    Populates all modules with linked records across varied statuses.
    """
    db = get_database()
    users_coll = db.users
    existing_users = await users_coll.count_documents({})
    
    if existing_users > 0 and not force_refresh:
        logger.info(f"Database already populated with {existing_users} users. Skipping seed.")
        return

    logger.info("Seeding realistic department project management data into MongoDB...")

    # Clear existing collections if refresh requested
    collections = [
        "departments", "users", "projects", "teams", "milestones", 
        "tasks", "submissions", "reviews", "git_activity", 
        "health_scores", "notifications", "audit_logs", "system_config"
    ]
    for c_name in collections:
        await db[c_name].delete_many({})

    now_dt = datetime.now(timezone.utc)
    now_iso = now_dt.isoformat()

    # 0. Departments
    departments_data = [
        {"_id": "dept-cse", "id": "dept-cse", "department_id": "dept-cse", "name": "Computer Science & Engineering", "code": "CSE", "hod_id": "usr-admin-01", "hod_name": "Dr. Anita Sharma", "coordinator_ids": ["usr-coord-01"], "class_advisor_ids": ["usr-adv-01"], "academic_year": "2025-2026", "is_active": True, "created_at": now_iso, "updated_at": now_iso},
        {"_id": "dept-aiml", "id": "dept-aiml", "department_id": "dept-aiml", "name": "Artificial Intelligence & Machine Learning", "code": "AIML", "hod_id": "usr-hod-aiml", "hod_name": "Dr. V. Sundaram", "coordinator_ids": ["usr-coord-aiml"], "class_advisor_ids": ["usr-adv-02"], "academic_year": "2025-2026", "is_active": True, "created_at": now_iso, "updated_at": now_iso},
        {"_id": "dept-ece", "id": "dept-ece", "department_id": "dept-ece", "name": "Electronics & Communication Engineering", "code": "ECE", "hod_id": None, "hod_name": None, "coordinator_ids": [], "class_advisor_ids": [], "academic_year": "2025-2026", "is_active": True, "created_at": now_iso, "updated_at": now_iso},
        {"_id": "dept-aids", "id": "dept-aids", "department_id": "dept-aids", "name": "Artificial Intelligence & Data Science", "code": "AI&DS", "hod_id": None, "hod_name": None, "coordinator_ids": [], "class_advisor_ids": [], "academic_year": "2025-2026", "is_active": True, "created_at": now_iso, "updated_at": now_iso},
        {"_id": "dept-eee", "id": "dept-eee", "department_id": "dept-eee", "name": "Electrical & Electronics Engineering", "code": "EEE", "hod_id": None, "hod_name": None, "coordinator_ids": [], "class_advisor_ids": [], "academic_year": "2025-2026", "is_active": True, "created_at": now_iso, "updated_at": now_iso},
        {"_id": "dept-mech", "id": "dept-mech", "department_id": "dept-mech", "name": "Mechanical Engineering", "code": "MECH", "hod_id": None, "hod_name": None, "coordinator_ids": [], "class_advisor_ids": [], "academic_year": "2025-2026", "is_active": True, "created_at": now_iso, "updated_at": now_iso},
        {"_id": "dept-civil", "id": "dept-civil", "department_id": "dept-civil", "name": "Civil Engineering", "code": "CIVIL", "hod_id": None, "hod_name": None, "coordinator_ids": [], "class_advisor_ids": [], "academic_year": "2025-2026", "is_active": True, "created_at": now_iso, "updated_at": now_iso},
    ]
    await db.departments.insert_many(departments_data)

    # 1. Users (Strictly preserving all existing sample accounts + adding team members)
    pw_hash = get_password_hash("Pulse@123")
    
    users_data = [
        # HOD / Admin CSE
        {
            "_id": "usr-admin-01",
            "email": "admin@pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Dr. Anita Sharma",
            "role": "HOD",
            "department": "Computer Science & Engineering",
            "department_code": "CSE",
            "designation": "Professor & Head of Department",
            "faculty_id": "FAC-CSE-001",
            "phone": "+91 98410 11001",
            "is_active": True,
            "created_at": now_iso
        },
        # Coordinator CSE
        {
            "_id": "usr-coord-01",
            "email": "coordinator@pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Dr. Rajesh Verma",
            "role": "COORDINATOR",
            "department": "Computer Science & Engineering",
            "department_code": "CSE",
            "designation": "Associate Professor & Capstone Coordinator",
            "faculty_id": "FAC-CSE-002",
            "phone": "+91 98410 11002",
            "is_active": True,
            "created_at": now_iso
        },
        # HOD AIML
        {
            "_id": "usr-hod-aiml",
            "email": "hod.aiml@pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Dr. V. Sundaram",
            "role": "HOD",
            "department": "Artificial Intelligence & Machine Learning",
            "department_code": "AIML",
            "designation": "Professor & Head of Department (AIML)",
            "faculty_id": "FAC-AIML-001",
            "phone": "+91 98410 11010",
            "is_active": True,
            "created_at": now_iso
        },
        # Coordinator AIML
        {
            "_id": "usr-coord-aiml",
            "email": "coord.aiml@pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Dr. Sneha Joshi",
            "role": "PROJECT_COORDINATOR",
            "department": "Artificial Intelligence & Machine Learning",
            "department_code": "AIML",
            "designation": "Associate Professor & Capstone Coordinator (AIML)",
            "faculty_id": "FAC-AIML-002",
            "phone": "+91 98410 11011",
            "is_active": True,
            "created_at": now_iso
        },
        # Guide AIML
        {
            "_id": "usr-guide-01",
            "email": "guide.sharma@pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Dr. K. Sharma",
            "role": "PROJECT_GUIDE",
            "department": "Artificial Intelligence & Machine Learning",
            "department_code": "AIML",
            "designation": "Professor (AI/ML Domain Lead)",
            "faculty_id": "FAC-AIML-003",
            "max_guide_capacity": 6,
            "current_projects": 2,
            "specialization": "Computer Vision, Edge SLAM & Deep Reinforcement Learning",
            "phone": "+91 98410 11003",
            "is_active": True,
            "created_at": now_iso
        },
        # Guide CSE 1
        {
            "_id": "usr-guide-02",
            "email": "guide.priya@pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Dr. Priya Nair",
            "role": "PROJECT_GUIDE",
            "department": "Computer Science & Engineering",
            "department_code": "CSE",
            "designation": "Associate Professor (Systems & Security)",
            "faculty_id": "FAC-CSE-003",
            "max_guide_capacity": 6,
            "current_projects": 3,
            "specialization": "Cybersecurity, IoT & Applied Cryptography",
            "phone": "+91 98410 11004",
            "is_active": True,
            "created_at": now_iso
        },
        # Guide CSE 2
        {
            "_id": "usr-guide-full",
            "email": "guide.rangan@pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Dr. K. Ranganathan",
            "role": "PROJECT_GUIDE",
            "department": "Computer Science & Engineering",
            "department_code": "CSE",
            "designation": "Associate Professor (Distributed Systems)",
            "faculty_id": "FAC-CSE-004",
            "max_guide_capacity": 4,
            "current_projects": 4,
            "specialization": "Distributed Computing, SCADA Security & Cloud",
            "phone": "+91 98410 11005",
            "is_active": True,
            "created_at": now_iso
        },
        # Advisor CSE
        {
            "_id": "usr-adv-01",
            "email": "advisor.raman@pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Dr. S. Raman",
            "role": "CLASS_ADVISOR",
            "department": "Computer Science & Engineering",
            "department_code": "CSE",
            "designation": "Assistant Professor & Class Advisor",
            "faculty_id": "FAC-CSE-005",
            "assigned_class": "IV CSE A",
            "year": "IV",
            "section": "A",
            "phone": "+91 98410 11020",
            "is_active": True,
            "created_at": now_iso
        },
        # Advisor AIML
        {
            "_id": "usr-adv-02",
            "email": "advisor.deepa@pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Dr. M. Deepa",
            "role": "CLASS_ADVISOR",
            "department": "Artificial Intelligence & Machine Learning",
            "department_code": "AIML",
            "designation": "Assistant Professor & Class Advisor",
            "faculty_id": "FAC-AIML-005",
            "assigned_class": "IV AIML A",
            "year": "IV",
            "section": "A",
            "phone": "+91 98410 11021",
            "is_active": True,
            "created_at": now_iso
        },
        # Students AIML
        {
            "_id": "usr-stud-01",
            "email": "aarav.patel@student.pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Aarav Patel",
            "role": "STUDENT",
            "department": "Artificial Intelligence & Machine Learning",
            "department_code": "AIML",
            "roll_number": "22AI0101",
            "year": "IV",
            "section": "A",
            "phone": "+91 98410 22001",
            "is_active": True,
            "created_at": now_iso
        },
        {
            "_id": "usr-stud-02",
            "email": "diya.sen@student.pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Diya Sen",
            "role": "STUDENT",
            "department": "Artificial Intelligence & Machine Learning",
            "department_code": "AIML",
            "roll_number": "22AI0102",
            "year": "IV",
            "section": "A",
            "phone": "+91 98410 22002",
            "is_active": True,
            "created_at": now_iso
        },
        {
            "_id": "usr-stud-03",
            "email": "rohan.gupta@student.pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Rohan Gupta",
            "role": "STUDENT",
            "department": "Artificial Intelligence & Machine Learning",
            "department_code": "AIML",
            "roll_number": "22AI0103",
            "year": "IV",
            "section": "A",
            "phone": "+91 98410 22003",
            "is_active": True,
            "created_at": now_iso
        },
        # Students CSE
        {
            "_id": "usr-stud-04",
            "email": "ananya.iyer@student.pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Ananya Iyer",
            "role": "STUDENT",
            "department": "Computer Science & Engineering",
            "department_code": "CSE",
            "roll_number": "22CS0104",
            "year": "IV",
            "section": "A",
            "phone": "+91 98410 22004",
            "is_active": True,
            "created_at": now_iso
        },
        {
            "_id": "usr-stud-05",
            "email": "vikram.singh@student.pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Vikram Singh",
            "role": "STUDENT",
            "department": "Computer Science & Engineering",
            "department_code": "CSE",
            "roll_number": "22CS0105",
            "year": "IV",
            "section": "A",
            "phone": "+91 98410 22005",
            "is_active": True,
            "created_at": now_iso
        },
        {
            "_id": "usr-stud-06",
            "email": "neha.reddy@student.pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Neha Reddy",
            "role": "STUDENT",
            "department": "Computer Science & Engineering",
            "department_code": "CSE",
            "roll_number": "22CS0106",
            "year": "IV",
            "section": "B",
            "phone": "+91 98410 22006",
            "is_active": True,
            "created_at": now_iso
        },
        {
            "_id": "usr-stud-07",
            "email": "kavya.nair@student.pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Kavya Nair",
            "role": "STUDENT",
            "department": "Computer Science & Engineering",
            "department_code": "CSE",
            "roll_number": "22CS0107",
            "year": "IV",
            "section": "A",
            "phone": "+91 98410 22007",
            "is_active": True,
            "created_at": now_iso
        },
        {
            "_id": "usr-stud-08",
            "email": "siddharth.m@student.pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Siddharth M",
            "role": "STUDENT",
            "department": "Computer Science & Engineering",
            "department_code": "CSE",
            "roll_number": "22CS0108",
            "year": "IV",
            "section": "A",
            "phone": "+91 98410 22008",
            "is_active": True,
            "created_at": now_iso
        }
    ]
    await db.users.insert_many(users_data)

    # 2. Projects
    projects_data = [
        {
            "_id": "prj-2026-001",
            "project_id": "PRJ-2026-001",
            "title": "Vision Transformer & Federated Learning for Multi-Hospital Mammography Diagnosis",
            "description": "Privacy-preserving distributed clinical imaging model trained across decoupled hospital nodes utilizing Vision Transformers and differential privacy budgets.",
            "domain": "AI/ML & Healthcare",
            "sub_domain": "Vision Transformers & Differential Privacy",
            "department": "Artificial Intelligence & Machine Learning",
            "department_code": "AIML",
            "academic_year": "2025-2026",
            "semester": 8,
            "year": "IV",
            "section": "A",
            "project_type": "Final Year Capstone",
            "repository_url": "https://github.com/pulse-team/federated-privacy-net",
            "start_date": "2026-01-10",
            "expected_completion_date": "2026-05-15",
            "status": "In Progress",
            "current_stage": "Review 2",
            "review_0_approved": True,
            "guide_id": "usr-guide-01",
            "guide_name": "Dr. K. Sharma",
            "coordinator_id": "usr-coord-aiml",
            "coordinator_name": "Dr. Sneha Joshi",
            "hod_id": "usr-hod-aiml",
            "hod_name": "Dr. V. Sundaram",
            "class_advisor_id": "usr-adv-02",
            "class_advisor_name": "Dr. M. Deepa",
            "class_advisor_acknowledged": True,
            "class_advisor_acknowledged_at": "2026-01-16T14:00:00Z",
            "programming_languages": ["Python", "C++"],
            "frameworks": ["PyTorch", "Flower (flwr)", "FastAPI", "React"],
            "database_system": "MongoDB",
            "ai_ml_technologies": ["Vision Transformers", "Differential Privacy", "Swin-T", "FedAvg"],
            "tools_platforms": ["Docker", "WandB", "Git", "Ubuntu 22.04"],
            "hardware_details": "NVIDIA RTX 4090 Workstation + Jetson Orin Nano edge simulation node",
            "created_at": now_iso,
            "updated_at": now_iso
        },
        {
            "_id": "prj-2026-002",
            "project_id": "PRJ-2026-002",
            "title": "Zero-Knowledge Rollup Layer-2 Protocol for High-Throughput Edge IoT Authentication",
            "description": "Cryptographic zk-SNARK rollup framework aggregating batch device attestations off-chain with succinct on-chain verification for smart-city IoT edge nodes.",
            "domain": "Cybersecurity & Blockchain",
            "sub_domain": "zk-SNARKs & IoT Security",
            "department": "Computer Science & Engineering",
            "department_code": "CSE",
            "academic_year": "2025-2026",
            "semester": 8,
            "year": "IV",
            "section": "A",
            "project_type": "Final Year Capstone",
            "repository_url": "https://github.com/pulse-team/zk-iot-rollup",
            "start_date": "2026-01-12",
            "expected_completion_date": "2026-05-20",
            "status": "In Progress",
            "current_stage": "Review 2",
            "review_0_approved": True,
            "guide_id": "usr-guide-02",
            "guide_name": "Dr. Priya Nair",
            "coordinator_id": "usr-coord-01",
            "coordinator_name": "Dr. Rajesh Verma",
            "hod_id": "usr-admin-01",
            "hod_name": "Dr. Anita Sharma",
            "class_advisor_id": "usr-adv-01",
            "class_advisor_name": "Dr. S. Raman",
            "class_advisor_acknowledged": True,
            "class_advisor_acknowledged_at": "2026-01-18T10:00:00Z",
            "programming_languages": ["Rust", "Solidity", "Go"],
            "frameworks": ["Circom", "SnarkJS", "Node.js"],
            "database_system": "PostgreSQL",
            "ai_ml_technologies": [],
            "tools_platforms": ["Hardhat", "Docker", "Git"],
            "hardware_details": "ESP32 microcontrollers + Intel NUC gateway",
            "created_at": now_iso,
            "updated_at": now_iso
        },
        {
            "_id": "prj-2026-003",
            "project_id": "PRJ-2026-003",
            "title": "Autonomous Drone Swarm Navigation in GPS-Denied Environments using Edge SLAM",
            "description": "Visual-inertial simultaneous localization and mapping (SLAM) running on embedded Jetson microcontrollers with decentralized consensus for disaster relief search-and-rescue.",
            "domain": "Robotics & Edge AI",
            "sub_domain": "Visual SLAM & Swarm Robotics",
            "department": "Artificial Intelligence & Machine Learning",
            "department_code": "AIML",
            "academic_year": "2025-2026",
            "semester": 8,
            "year": "IV",
            "section": "A",
            "project_type": "Final Year Capstone",
            "repository_url": "https://github.com/pulse-team/drone-swarm-slam",
            "start_date": "2026-01-15",
            "expected_completion_date": "2026-05-25",
            "status": "At Risk",
            "current_stage": "Review 1",
            "review_0_approved": True,
            "guide_id": "usr-guide-01",
            "guide_name": "Dr. K. Sharma",
            "coordinator_id": "usr-coord-aiml",
            "coordinator_name": "Dr. Sneha Joshi",
            "hod_id": "usr-hod-aiml",
            "hod_name": "Dr. V. Sundaram",
            "class_advisor_id": "usr-adv-02",
            "class_advisor_name": "Dr. M. Deepa",
            "class_advisor_acknowledged": True,
            "programming_languages": ["C++", "Python"],
            "frameworks": ["ROS2 Galactic", "PX4 Autopilot", "OpenCV"],
            "database_system": "SQLite",
            "ai_ml_technologies": ["Edge SLAM", "Reinforcement Learning"],
            "tools_platforms": ["Gazebo Simulator", "Git", "JetPack 5.1"],
            "hardware_details": "NVIDIA Jetson Nano + Intel RealSense D435i Camera",
            "created_at": now_iso,
            "updated_at": now_iso
        },
        {
            "_id": "prj-2026-004",
            "project_id": "PRJ-2026-004",
            "title": "Adaptive Edge-AI Intrusion Detection System for Critical Industrial SCADA Infrastructure",
            "description": "Real-time anomaly detection engine analyzing Modbus/DNP3 industrial protocols utilizing lightweight graph convolutional neural networks.",
            "domain": "Cybersecurity & Networks",
            "sub_domain": "SCADA Security & GNNs",
            "department": "Computer Science & Engineering",
            "department_code": "CSE",
            "academic_year": "2025-2026",
            "semester": 8,
            "year": "IV",
            "section": "A",
            "project_type": "Research Project",
            "repository_url": "https://github.com/pulse-team/scada-edge-ids",
            "start_date": "2026-01-18",
            "expected_completion_date": "2026-05-18",
            "status": "Needs Attention",
            "current_stage": "Review 2",
            "review_0_approved": True,
            "guide_id": "usr-guide-full",
            "guide_name": "Dr. K. Ranganathan",
            "coordinator_id": "usr-coord-01",
            "coordinator_name": "Dr. Rajesh Verma",
            "hod_id": "usr-admin-01",
            "hod_name": "Dr. Anita Sharma",
            "class_advisor_id": "usr-adv-01",
            "class_advisor_name": "Dr. S. Raman",
            "class_advisor_acknowledged": True,
            "programming_languages": ["Python", "C"],
            "frameworks": ["PyTorch Geometric", "Scapy", "FastAPI"],
            "database_system": "TimescaleDB",
            "ai_ml_technologies": ["Graph Convolutional Networks", "Anomaly Detection"],
            "tools_platforms": ["Wireshark", "Docker", "Git"],
            "hardware_details": "Raspberry Pi 4 Cluster simulating SCADA RTUs",
            "created_at": now_iso,
            "updated_at": now_iso
        },
        {
            "_id": "prj-2026-005",
            "project_id": "PRJ-2026-005",
            "title": "Smart Campus Edge Surveillance & Autonomous Anomaly Detection",
            "description": "Real-time automated crowd monitoring, anomaly tracking, and license plate recognition deployed across high-density campus checkpoints.",
            "domain": "Computer Vision & IoT",
            "sub_domain": "YOLOv8 & DeepSORT Edge Analytics",
            "department": "Computer Science & Engineering",
            "department_code": "CSE",
            "academic_year": "2025-2026",
            "semester": 8,
            "year": "IV",
            "section": "A",
            "project_type": "Final Year Capstone",
            "repository_url": "https://github.com/pulse-team/campus-edge-surveillance",
            "start_date": "2026-01-22",
            "expected_completion_date": "2026-05-28",
            "status": "Approved",
            "current_stage": "Review 1",
            "review_0_approved": True,
            "guide_id": "usr-guide-02",
            "guide_name": "Dr. Priya Nair",
            "coordinator_id": "usr-coord-01",
            "coordinator_name": "Dr. Rajesh Verma",
            "hod_id": "usr-admin-01",
            "hod_name": "Dr. Anita Sharma",
            "class_advisor_id": "usr-adv-01",
            "class_advisor_name": "Dr. S. Raman",
            "class_advisor_acknowledged": True,
            "programming_languages": ["Python", "JavaScript"],
            "frameworks": ["OpenCV", "Flask", "React", "TailwindCSS"],
            "database_system": "MongoDB",
            "ai_ml_technologies": ["YOLOv8", "DeepSORT"],
            "tools_platforms": ["Docker", "Git"],
            "hardware_details": "NVIDIA Jetson Xavier NX",
            "created_at": now_iso,
            "updated_at": now_iso
        },
        {
            "_id": "prj-2025-010",
            "project_id": "PRJ-2025-010",
            "title": "Decentralized Energy Trading Microgrid with Automated Smart Contracts",
            "description": "Peer-to-peer renewable energy trading protocol leveraging automated market maker liquidity pools and tamper-proof IoT smart metering.",
            "domain": "Energy Systems & Blockchain",
            "sub_domain": "P2P Energy Markets & Smart Grids",
            "department": "Computer Science & Engineering",
            "department_code": "CSE",
            "academic_year": "2025-2026",
            "semester": 8,
            "year": "IV",
            "section": "A",
            "project_type": "Final Year Capstone",
            "repository_url": "https://github.com/pulse-team/p2p-microgrid-exchange",
            "start_date": "2025-08-01",
            "expected_completion_date": "2026-01-10",
            "status": "Completed",
            "current_stage": "Review 6",
            "review_0_approved": True,
            "guide_id": "usr-guide-02",
            "guide_name": "Dr. Priya Nair",
            "coordinator_id": "usr-coord-01",
            "coordinator_name": "Dr. Rajesh Verma",
            "hod_id": "usr-admin-01",
            "hod_name": "Dr. Anita Sharma",
            "class_advisor_id": "usr-adv-01",
            "class_advisor_name": "Dr. S. Raman",
            "class_advisor_acknowledged": True,
            "programming_languages": ["Solidity", "Python", "Rust"],
            "frameworks": ["Brownie", "FastAPI", "React"],
            "database_system": "PostgreSQL",
            "ai_ml_technologies": ["Time Series Forecasting"],
            "tools_platforms": ["Hardhat", "Ganache", "Docker"],
            "hardware_details": "Smart Power Meter Simulators + Modbus Bridges",
            "created_at": "2025-08-01T09:00:00Z",
            "updated_at": now_iso
        }
    ]
    await db.projects.insert_many(projects_data)

    # 3. Teams
    teams_data = [
        {
            "_id": "team-01",
            "project_id": "PRJ-2026-001",
            "name": "Team Synapse AI",
            "members": [
                {"student_id": "usr-stud-01", "student_name": "Aarav Patel", "student_email": "aarav.patel@student.pulse.edu", "roll_number": "22AI0101", "role": "Team Leader", "joined_at": "2026-01-10T10:00:00Z"},
                {"student_id": "usr-stud-02", "student_name": "Diya Sen", "student_email": "diya.sen@student.pulse.edu", "roll_number": "22AI0102", "role": "Developer", "joined_at": "2026-01-10T10:00:00Z"},
                {"student_id": "usr-stud-03", "student_name": "Rohan Gupta", "student_email": "rohan.gupta@student.pulse.edu", "roll_number": "22AI0103", "role": "Research", "joined_at": "2026-01-10T10:00:00Z"}
            ],
            "created_at": now_iso
        },
        {
            "_id": "team-02",
            "project_id": "PRJ-2026-002",
            "name": "Team ZeroTrust",
            "members": [
                {"student_id": "usr-stud-04", "student_name": "Ananya Iyer", "student_email": "ananya.iyer@student.pulse.edu", "roll_number": "22CS0104", "role": "Team Leader", "joined_at": "2026-01-12T10:00:00Z"},
                {"student_id": "usr-stud-05", "student_name": "Vikram Singh", "student_email": "vikram.singh@student.pulse.edu", "roll_number": "22CS0105", "role": "Developer", "joined_at": "2026-01-12T10:00:00Z"}
            ],
            "created_at": now_iso
        },
        {
            "_id": "team-03",
            "project_id": "PRJ-2026-003",
            "name": "Team AeroSwarm",
            "members": [
                {"student_id": "usr-stud-06", "student_name": "Neha Reddy", "student_email": "neha.reddy@student.pulse.edu", "roll_number": "22CS0106", "role": "Team Leader", "joined_at": "2026-01-15T10:00:00Z"},
                {"student_id": "usr-stud-02", "student_name": "Diya Sen", "student_email": "diya.sen@student.pulse.edu", "roll_number": "22AI0102", "role": "Developer", "joined_at": "2026-01-15T10:00:00Z"}
            ],
            "created_at": now_iso
        },
        {
            "_id": "team-04",
            "project_id": "PRJ-2026-004",
            "name": "Team SCADA-Shield",
            "members": [
                {"student_id": "usr-stud-07", "student_name": "Kavya Nair", "student_email": "kavya.nair@student.pulse.edu", "roll_number": "22CS0107", "role": "Team Leader", "joined_at": "2026-01-18T10:00:00Z"},
                {"student_id": "usr-stud-08", "student_name": "Siddharth M", "student_email": "siddharth.m@student.pulse.edu", "roll_number": "22CS0108", "role": "Developer", "joined_at": "2026-01-18T10:00:00Z"}
            ],
            "created_at": now_iso
        },
        {
            "_id": "team-05",
            "project_id": "PRJ-2026-005",
            "name": "Team CampusVision",
            "members": [
                {"student_id": "usr-stud-05", "student_name": "Vikram Singh", "student_email": "vikram.singh@student.pulse.edu", "roll_number": "22CS0105", "role": "Team Leader", "joined_at": "2026-01-22T10:00:00Z"},
                {"student_id": "usr-stud-06", "student_name": "Neha Reddy", "student_email": "neha.reddy@student.pulse.edu", "roll_number": "22CS0106", "role": "Developer", "joined_at": "2026-01-22T10:00:00Z"}
            ],
            "created_at": now_iso
        },
        {
            "_id": "team-06",
            "project_id": "PRJ-2025-010",
            "name": "Team GreenGrid",
            "members": [
                {"student_id": "usr-stud-04", "student_name": "Ananya Iyer", "student_email": "ananya.iyer@student.pulse.edu", "roll_number": "22CS0104", "role": "Team Leader", "joined_at": "2025-08-01T10:00:00Z"},
                {"student_id": "usr-stud-03", "student_name": "Rohan Gupta", "student_email": "rohan.gupta@student.pulse.edu", "roll_number": "22AI0103", "role": "Developer", "joined_at": "2025-08-01T10:00:00Z"}
            ],
            "created_at": now_iso
        }
    ]
    await db.teams.insert_many(teams_data)

    # 4. Milestones
    all_milestones = []
    
    # PRJ-2026-001 Milestones
    all_milestones.extend([
        {"_id": "ms-01", "project_id": "PRJ-2026-001", "title": "Milestone 1: Problem Definition & Literature Survey", "description": "Comparative study of existing Vision Transformer backbones on INbreast & CBIS-DDSM datasets.", "start_date": "2026-01-15", "due_date": "2026-01-30", "order_index": 1, "completion_percentage": 100.0, "status": "Approved", "submission_requirement": "IEEE-format literature review and proposal document", "submission_status": "Approved", "faculty_feedback": "Excellent rigor in mathematical comparison of self-attention mechanisms. Approved.", "faculty_score": 92.0, "created_at": now_iso},
        {"_id": "ms-02", "project_id": "PRJ-2026-001", "title": "Milestone 2: Requirement Analysis & Dataset Preparation", "description": "DICOM preprocessing pipeline, normalization, data augmentation, and federated client simulation harness setup.", "start_date": "2026-02-01", "due_date": "2026-02-20", "order_index": 2, "completion_percentage": 100.0, "status": "Approved", "submission_requirement": "SRS Document and data ingestion validation notebook", "submission_status": "Approved", "faculty_feedback": "Preprocessing steps well verified. Check for class imbalance in benign vs malignant slices.", "faculty_score": 88.0, "created_at": now_iso},
        {"_id": "ms-03", "project_id": "PRJ-2026-001", "title": "Milestone 3: System Design & Federated Architecture", "description": "Design of FedAvg/FedProx server aggregator, differential privacy clipping, and microservices API contracts.", "start_date": "2026-02-22", "due_date": "2026-03-15", "order_index": 3, "completion_percentage": 85.0, "status": "In Progress", "submission_requirement": "System Architecture Design Document & Sequence Diagrams", "submission_status": "Submitted", "faculty_feedback": "Architecture is well structured. Ensure client dropouts are handled gracefully.", "faculty_score": 85.0, "created_at": now_iso},
        {"_id": "ms-04", "project_id": "PRJ-2026-001", "title": "Milestone 4: Core Implementation & Model Training", "description": "Training Vision Transformers over PyTorch Flower federated learning framework with WandB telemetry.", "start_date": "2026-03-16", "due_date": "2026-04-10", "order_index": 4, "completion_percentage": 40.0, "status": "In Progress", "submission_requirement": "Source code repository checkpoint & training loss convergence curves", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso},
        {"_id": "ms-05", "project_id": "PRJ-2026-001", "title": "Milestone 5: Validation, Testing & Security Audit", "description": "Differential privacy leakage evaluation and multi-metric ROC-AUC verification.", "start_date": "2026-04-11", "due_date": "2026-04-30", "order_index": 5, "completion_percentage": 0.0, "status": "Not Started", "submission_requirement": "Comprehensive test audit report", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso},
        {"_id": "ms-06", "project_id": "PRJ-2026-001", "title": "Milestone 6: Final Presentation & Capstone Thesis", "description": "Final project presentation to evaluation committee and published technical thesis.", "start_date": "2026-05-01", "due_date": "2026-05-15", "order_index": 6, "completion_percentage": 0.0, "status": "Not Started", "submission_requirement": "Final thesis report & demo recording", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso}
    ])

    # PRJ-2026-002 Milestones
    all_milestones.extend([
        {"_id": "ms-prj2-01", "project_id": "PRJ-2026-002", "title": "Milestone 1: Cryptographic Primitives & Circom Circuits", "description": "Design of R1CS arithmetic circuits and Ed25519 device signature verification circuits in Circom 2.1.", "start_date": "2026-01-16", "due_date": "2026-02-05", "order_index": 1, "completion_percentage": 100.0, "status": "Approved", "submission_requirement": "Cryptographic specification & circuit verification test suite", "submission_status": "Approved", "faculty_feedback": "Rigorous circuit constraint bounds verified. Zero-knowledge soundness established.", "faculty_score": 90.0, "created_at": now_iso},
        {"_id": "ms-prj2-02", "project_id": "PRJ-2026-002", "title": "Milestone 2: Aggregator Architecture & Security Verification", "description": "Off-chain transaction aggregator service bundling 100 IoT device attestations per proof round.", "start_date": "2026-02-06", "due_date": "2026-02-25", "order_index": 2, "completion_percentage": 100.0, "status": "Approved", "submission_requirement": "Aggregator design document & memory benchmark report", "submission_status": "Approved", "faculty_feedback": "Threat model addresses replay attacks adequately. Approved.", "faculty_score": 86.0, "created_at": now_iso},
        {"_id": "ms-prj2-03", "project_id": "PRJ-2026-002", "title": "Milestone 3: Smart Contract Rollup Verifier on Sepolia", "description": "Solidity smart contract verifying Groth16 proofs on-chain with minimal gas consumption.", "start_date": "2026-02-26", "due_date": "2026-03-20", "order_index": 3, "completion_percentage": 75.0, "status": "In Progress", "submission_requirement": "Contract deployment artifact & gas profile benchmark", "submission_status": "Submitted", "faculty_feedback": "Gas profiling is promising (< 250k gas per batch). Ensure reentrancy guards are strictly configured.", "faculty_score": 84.0, "created_at": now_iso},
        {"_id": "ms-prj2-04", "project_id": "PRJ-2026-002", "title": "Milestone 4: Edge Firmware & ESP32 Integration", "description": "Lightweight cryptographic attestation library running on embedded ESP32 IoT nodes.", "start_date": "2026-03-21", "due_date": "2026-04-12", "order_index": 4, "completion_percentage": 30.0, "status": "In Progress", "submission_requirement": "Firmware binary & serial telemetry log archive", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso},
        {"_id": "ms-prj2-05", "project_id": "PRJ-2026-002", "title": "Milestone 5: Gas Optimization & Throughput Benchmarking", "description": "Load testing rollup aggregator under 500 TPS simulated IoT edge traffic.", "start_date": "2026-04-13", "due_date": "2026-05-02", "order_index": 5, "completion_percentage": 0.0, "status": "Not Started", "submission_requirement": "Throughput benchmark report", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso},
        {"_id": "ms-prj2-06", "project_id": "PRJ-2026-002", "title": "Milestone 6: Final Capstone Defense & Whitepaper", "description": "Final project defense presentation and publication-ready IEEE blockchain paper.", "start_date": "2026-05-03", "due_date": "2026-05-20", "order_index": 6, "completion_percentage": 0.0, "status": "Not Started", "submission_requirement": "Final thesis & camera-ready manuscript", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso}
    ])

    # PRJ-2026-003 Milestones (At-risk demonstration project)
    all_milestones.extend([
        {"_id": "ms-07", "project_id": "PRJ-2026-003", "title": "Milestone 1: Swarm Communication Protocols & Mesh Topology", "description": "Design of peer-to-peer ROS2 micro-DDS mesh network.", "start_date": "2026-01-20", "due_date": "2026-02-10", "order_index": 1, "completion_percentage": 45.0, "status": "Delayed", "submission_requirement": "Communication protocol specification", "submission_status": "Rejected", "faculty_feedback": "Submissions are overdue by 12 days. Correction requested on UDP broadcast vulnerabilities.", "faculty_score": 42.0, "created_at": now_iso},
        {"_id": "ms-08", "project_id": "PRJ-2026-003", "title": "Milestone 2: Edge SLAM Visual Odometry on Jetson Nano", "description": "Implementation of visual odometry on embedded Jetson microcontrollers.", "start_date": "2026-02-12", "due_date": "2026-03-05", "order_index": 2, "completion_percentage": 15.0, "status": "Delayed", "submission_requirement": "Benchmarking report", "submission_status": "Pending", "faculty_feedback": "No progress reported in the last 2 weeks.", "faculty_score": 30.0, "created_at": now_iso},
        {"_id": "ms-prj3-03", "project_id": "PRJ-2026-003", "title": "Milestone 3: Decentralized Consensus & Collision Avoidance", "description": "Implementation of potential field obstacle avoidance in GPS-denied enclosures.", "start_date": "2026-03-06", "due_date": "2026-03-30", "order_index": 3, "completion_percentage": 0.0, "status": "Not Started", "submission_requirement": "Consensus algorithm simulation logs", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso},
        {"_id": "ms-prj3-04", "project_id": "PRJ-2026-003", "title": "Milestone 4: Gazebo Hardware-in-the-Loop Simulation", "description": "Flight dynamics simulation with 4 simulated quadrotors.", "start_date": "2026-04-01", "due_date": "2026-04-20", "order_index": 4, "completion_percentage": 0.0, "status": "Not Started", "submission_requirement": "Simulation flight trajectory logs", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso},
        {"_id": "ms-prj3-05", "project_id": "PRJ-2026-003", "title": "Milestone 5: Field Flight Trials & Enclosure Tests", "description": "Real hardware tests in indoor obstacle course.", "start_date": "2026-04-21", "due_date": "2026-05-10", "order_index": 5, "completion_percentage": 0.0, "status": "Not Started", "submission_requirement": "Trial telemetry dataset", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso},
        {"_id": "ms-prj3-06", "project_id": "PRJ-2026-003", "title": "Milestone 6: Final Capstone Viva Voce & Demonstration", "description": "Live obstacle traversal demonstration for academic committee.", "start_date": "2026-05-11", "due_date": "2026-05-25", "order_index": 6, "completion_percentage": 0.0, "status": "Not Started", "submission_requirement": "Final thesis & flight demo video", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso}
    ])

    # PRJ-2026-004 Milestones (Needs Attention demonstration project)
    all_milestones.extend([
        {"_id": "ms-prj4-01", "project_id": "PRJ-2026-004", "title": "Milestone 1: Modbus & DNP3 Industrial Protocol Parser", "description": "Construction of wire-level packet dissector extracting industrial control command payloads.", "start_date": "2026-01-20", "due_date": "2026-02-12", "order_index": 1, "completion_percentage": 100.0, "status": "Approved", "submission_requirement": "Protocol decoder source code & PCAP validation logs", "submission_status": "Approved", "faculty_feedback": "Parser successfully decodes function codes and discrete inputs.", "faculty_score": 85.0, "created_at": now_iso},
        {"_id": "ms-prj4-02", "project_id": "PRJ-2026-004", "title": "Milestone 2: Graph Representation of SCADA Telemetry", "description": "Mapping device topologies, PLC communication graphs, and message frequency vectors into PyG graphs.", "start_date": "2026-02-14", "due_date": "2026-03-02", "order_index": 2, "completion_percentage": 100.0, "status": "Approved", "submission_requirement": "Graph adjacency matrix pipeline & documentation", "submission_status": "Approved", "faculty_feedback": "Adjacency matrix correctly embeds temporal edge weights.", "faculty_score": 82.0, "created_at": now_iso},
        {"_id": "ms-prj4-03", "project_id": "PRJ-2026-004", "title": "Milestone 3: GCN Anomaly Detection Architecture", "description": "Lightweight 2-layer Graph Convolutional Network identifying anomalous PLC command bursts.", "start_date": "2026-03-04", "due_date": "2026-03-24", "order_index": 3, "completion_percentage": 50.0, "status": "In Progress", "submission_requirement": "PyTorch Geometric training harness & model loss curves", "submission_status": "Submitted", "faculty_feedback": "Model is training; reduce inference latency on edge Raspberry Pis.", "faculty_score": 78.0, "created_at": now_iso},
        {"_id": "ms-prj4-04", "project_id": "PRJ-2026-004", "title": "Milestone 4: Raspberry Pi 4 RTU Cluster Simulation", "description": "Deployment of simulated SCADA RTUs transmitting cyclic telemetry packets.", "start_date": "2026-03-25", "due_date": "2026-04-14", "order_index": 4, "completion_percentage": 20.0, "status": "In Progress", "submission_requirement": "Hardware test bench setup report", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso},
        {"_id": "ms-prj4-05", "project_id": "PRJ-2026-004", "title": "Milestone 5: Attack Injection & Empirical Benchmark", "description": "Benchmarking detection recall against replay, MITM, and false data injection attacks.", "start_date": "2026-04-15", "due_date": "2026-05-04", "order_index": 5, "completion_percentage": 0.0, "status": "Not Started", "submission_requirement": "Empirical confusion matrix & ROC curve report", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso},
        {"_id": "ms-prj4-06", "project_id": "PRJ-2026-004", "title": "Milestone 6: Final Capstone Defense & Security Audit", "description": "Final defense presentation to faculty review panel.", "start_date": "2026-05-05", "due_date": "2026-05-18", "order_index": 6, "completion_percentage": 0.0, "status": "Not Started", "submission_requirement": "Final thesis report & security hardening recommendations", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso}
    ])

    # PRJ-2026-005 Milestones
    all_milestones.extend([
        {"_id": "ms-prj5-01", "project_id": "PRJ-2026-005", "title": "Milestone 1: Camera Topology & Video Stream Ingestion", "description": "RTSP video streaming pipeline connecting 6 simulated campus cameras.", "start_date": "2026-01-25", "due_date": "2026-02-18", "order_index": 1, "completion_percentage": 30.0, "status": "In Progress", "submission_requirement": "Camera network architecture diagram & frame rate benchmark", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso},
        {"_id": "ms-prj5-02", "project_id": "PRJ-2026-005", "title": "Milestone 2: YOLOv8 Fine-Tuning & Object Detection", "description": "Retraining YOLOv8 nano model on campus pedestrian and vehicle dataset.", "start_date": "2026-02-20", "due_date": "2026-03-15", "order_index": 2, "completion_percentage": 0.0, "status": "Not Started", "submission_requirement": "Trained weights checkpoint & mAP evaluation curves", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso},
        {"_id": "ms-prj5-03", "project_id": "PRJ-2026-005", "title": "Milestone 3: DeepSORT Multi-Object Tracking", "description": "Real-time trajectory tracking and pedestrian re-identification across overlapping cameras.", "start_date": "2026-03-16", "due_date": "2026-04-05", "order_index": 3, "completion_percentage": 0.0, "status": "Not Started", "submission_requirement": "Tracking accuracy benchmark", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso},
        {"_id": "ms-prj5-04", "project_id": "PRJ-2026-005", "title": "Milestone 4: Anomaly Alerting & Edge Dispatcher", "description": "Automated security alert generation upon loitering or perimeter breach detection.", "start_date": "2026-04-06", "due_date": "2026-04-25", "order_index": 4, "completion_percentage": 0.0, "status": "Not Started", "submission_requirement": "Dispatcher service code & notification tests", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso},
        {"_id": "ms-prj5-05", "project_id": "PRJ-2026-005", "title": "Milestone 5: Dashboard & Map Telemetry Visualization", "description": "Interactive Web dashboard displaying live campus map and incident markers.", "start_date": "2026-04-26", "due_date": "2026-05-15", "order_index": 5, "completion_percentage": 0.0, "status": "Not Started", "submission_requirement": "Frontend demo recording", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso},
        {"_id": "ms-prj5-06", "project_id": "PRJ-2026-005", "title": "Milestone 6: Final Capstone Defense", "description": "Live demonstration and thesis defense.", "start_date": "2026-05-16", "due_date": "2026-05-28", "order_index": 6, "completion_percentage": 0.0, "status": "Not Started", "submission_requirement": "Final thesis & demo logs", "submission_status": "Pending", "faculty_feedback": None, "faculty_score": None, "created_at": now_iso}
    ])

    # PRJ-2025-010 Milestones (Completed benchmark capstone)
    for i, title in enumerate([
        "Milestone 1: Market Mechanism & Energy Tokenization Architecture",
        "Milestone 2: Smart Contract Order Book & Automated Market Maker",
        "Milestone 3: Modbus Smart Meter Bridge & Telemetry Ingestion",
        "Milestone 4: Decentralized Liquidity Pool & Settlement Testing",
        "Milestone 5: Grid Fault Simulation & Stress Testing",
        "Milestone 6: Final Capstone Viva Voce & Published Thesis"
    ], 1):
        all_milestones.append({
            "_id": f"ms-prj10-0{i}",
            "project_id": "PRJ-2025-010",
            "title": title,
            "description": f"Completed phase #{i} deliverables for Decentralized Energy Trading Microgrid.",
            "start_date": f"2025-0{7+i if i <= 2 else i-2}-01",
            "due_date": f"2025-0{7+i if i <= 2 else i-2}-28",
            "order_index": i,
            "completion_percentage": 100.0,
            "status": "Approved",
            "submission_requirement": "Technical report, smart contract artifacts & test validation",
            "submission_status": "Approved",
            "faculty_feedback": "Rigorous engineering quality and validated smart contract security.",
            "faculty_score": 94.0,
            "created_at": "2025-08-01T10:00:00Z"
        })

    await db.milestones.insert_many(all_milestones)

    # 5. Tasks (Varied across COMPLETED, IN_PROGRESS, TODO, OVERDUE)
    all_tasks = []

    # PRJ-2026-001 Tasks
    all_tasks.extend([
        {"_id": "task-01", "project_id": "PRJ-2026-001", "milestone_id": "ms-01", "title": "Draft INbreast Dataset Survey & Literature Matrix", "description": "Tabulate sensitivity, specificity, and backbone parameters of existing papers.", "assigned_student_id": "usr-stud-03", "assigned_student_name": "Rohan Gupta", "priority": "HIGH", "due_date": "2026-01-25", "status": "COMPLETED", "completion_date": "2026-01-24T18:00:00Z", "created_at": now_iso},
        {"_id": "task-02", "project_id": "PRJ-2026-001", "milestone_id": "ms-02", "title": "Implement DICOM Clahe & Image Rescaling Pipeline", "description": "Apply contrast limited adaptive histogram equalization to enhance micro-calcifications.", "assigned_student_id": "usr-stud-02", "assigned_student_name": "Diya Sen", "priority": "HIGH", "due_date": "2026-02-15", "status": "COMPLETED", "completion_date": "2026-02-14T14:30:00Z", "created_at": now_iso},
        {"_id": "task-03", "project_id": "PRJ-2026-001", "milestone_id": "ms-03", "title": "Develop Flower Federated Client Strategy Module", "description": "Construct custom NumPyClient with differential privacy noise addition.", "assigned_student_id": "usr-stud-01", "assigned_student_name": "Aarav Patel", "priority": "CRITICAL", "due_date": "2026-03-10", "status": "COMPLETED", "completion_date": "2026-03-09T17:15:00Z", "created_at": now_iso},
        {"_id": "task-04", "project_id": "PRJ-2026-001", "milestone_id": "ms-03", "title": "Containerize Federated Aggregator in Docker Compose", "description": "Build lightweight reproducible container deployment for simulation nodes.", "assigned_student_id": "usr-stud-01", "assigned_student_name": "Aarav Patel", "priority": "MEDIUM", "due_date": "2026-03-12", "status": "COMPLETED", "completion_date": "2026-03-11T20:00:00Z", "created_at": now_iso},
        {"_id": "task-05", "project_id": "PRJ-2026-001", "milestone_id": "ms-04", "title": "Integrate Swin-Transformer Feature Extractor", "description": "Implement shifted-window multi-head attention module in PyTorch.", "assigned_student_id": "usr-stud-02", "assigned_student_name": "Diya Sen", "priority": "CRITICAL", "due_date": "2026-03-25", "status": "IN_PROGRESS", "completion_date": None, "created_at": now_iso},
        {"_id": "task-06", "project_id": "PRJ-2026-001", "milestone_id": "ms-04", "title": "Configure WandB Model Checkpoint Telemetry", "description": "Track learning rate schedules, client drift, and loss convergence.", "assigned_student_id": "usr-stud-01", "assigned_student_name": "Aarav Patel", "priority": "MEDIUM", "due_date": "2026-03-28", "status": "IN_PROGRESS", "completion_date": None, "created_at": now_iso},
        {"_id": "task-07", "project_id": "PRJ-2026-001", "milestone_id": "ms-04", "title": "Prepare Clinical Evaluation Metric Scripts (AUC-ROC & F1)", "description": "Implement multi-threshold evaluation suite.", "assigned_student_id": "usr-stud-03", "assigned_student_name": "Rohan Gupta", "priority": "HIGH", "due_date": "2026-04-05", "status": "TODO", "completion_date": None, "created_at": now_iso}
    ])

    # PRJ-2026-002 Tasks
    all_tasks.extend([
        {"_id": "task-prj2-01", "project_id": "PRJ-2026-002", "milestone_id": "ms-prj2-01", "title": "Define Circom 2.1 Arithmetic Circuits", "description": "Construct Ed25519 signature verification constraint system with 18k R1CS constraints.", "assigned_student_id": "usr-stud-04", "assigned_student_name": "Ananya Iyer", "priority": "CRITICAL", "due_date": "2026-01-28", "status": "COMPLETED", "completion_date": "2026-01-27T16:00:00Z", "created_at": now_iso},
        {"_id": "task-prj2-02", "project_id": "PRJ-2026-002", "milestone_id": "ms-prj2-01", "title": "Generate Groth16 Trusted Setup Powers-of-Tau", "description": "Execute ceremony phase 1 and generate verification keys with snarkjs.", "assigned_student_id": "usr-stud-05", "assigned_student_name": "Vikram Singh", "priority": "HIGH", "due_date": "2026-02-04", "status": "COMPLETED", "completion_date": "2026-02-03T19:30:00Z", "created_at": now_iso},
        {"_id": "task-prj2-03", "project_id": "PRJ-2026-002", "milestone_id": "ms-prj2-02", "title": "Implement Batch Proof Verifier Solidity Contract", "description": "Construct gas-optimized zk-rollup on-chain verifier with custom elliptic curve pairing precompiles.", "assigned_student_id": "usr-stud-04", "assigned_student_name": "Ananya Iyer", "priority": "HIGH", "due_date": "2026-02-22", "status": "COMPLETED", "completion_date": "2026-02-21T14:00:00Z", "created_at": now_iso},
        {"_id": "task-prj2-04", "project_id": "PRJ-2026-002", "milestone_id": "ms-prj2-03", "title": "Compile Circom to WebAssembly and C++ Witnesses", "description": "Generate witness calculation engine for edge authentication gateway.", "assigned_student_id": "usr-stud-05", "assigned_student_name": "Vikram Singh", "priority": "MEDIUM", "due_date": "2026-03-12", "status": "IN_PROGRESS", "completion_date": None, "created_at": now_iso},
        {"_id": "task-prj2-05", "project_id": "PRJ-2026-002", "milestone_id": "ms-prj2-03", "title": "Deploy Sepolia Testnet Rollup Aggregator Contract", "description": "Publish smart contract to Sepolia testnet and verify bytecode on Etherscan.", "assigned_student_id": "usr-stud-04", "assigned_student_name": "Ananya Iyer", "priority": "HIGH", "due_date": "2026-03-18", "status": "IN_PROGRESS", "completion_date": None, "created_at": now_iso},
        {"_id": "task-prj2-06", "project_id": "PRJ-2026-002", "milestone_id": "ms-prj2-04", "title": "Flash ESP32 Microcontrollers with Ed25519 Keys", "description": "Store cryptographic root keys in ESP32 secure flash partition.", "assigned_student_id": "usr-stud-05", "assigned_student_name": "Vikram Singh", "priority": "MEDIUM", "due_date": "2026-03-30", "status": "TODO", "completion_date": None, "created_at": now_iso},
        {"_id": "task-prj2-07", "project_id": "PRJ-2026-002", "milestone_id": "ms-prj2-05", "title": "Stress Test Rollup Throughput at 500 TPS", "description": "Benchmark memory consumption, batch processing latency, and network overhead.", "assigned_student_id": "usr-stud-04", "assigned_student_name": "Ananya Iyer", "priority": "LOW", "due_date": "2026-04-20", "status": "TODO", "completion_date": None, "created_at": now_iso}
    ])

    # PRJ-2026-003 Tasks (Demonstrating OVERDUE tasks)
    all_tasks.extend([
        {"_id": "task-08", "project_id": "PRJ-2026-003", "milestone_id": "ms-07", "title": "Setup ROS2 Galactic on Jetson Nano", "description": "Flash OS image and resolve CUDA library conflicts.", "assigned_student_id": "usr-stud-06", "assigned_student_name": "Neha Reddy", "priority": "CRITICAL", "due_date": "2026-02-05", "status": "OVERDUE", "completion_date": None, "created_at": now_iso},
        {"_id": "task-09", "project_id": "PRJ-2026-003", "milestone_id": "ms-07", "title": "Calibrate Intel RealSense D435i Camera Sensor", "description": "Compute intrinsic and extrinsic camera matrix for SLAM tracking.", "assigned_student_id": "usr-stud-06", "assigned_student_name": "Neha Reddy", "priority": "HIGH", "due_date": "2026-02-08", "status": "OVERDUE", "completion_date": None, "created_at": now_iso},
        {"_id": "task-prj3-03", "project_id": "PRJ-2026-003", "milestone_id": "ms-08", "title": "Configure Fast-DDS Discovery Server", "description": "Setup mesh discovery without relying on central multicast router.", "assigned_student_id": "usr-stud-02", "assigned_student_name": "Diya Sen", "priority": "MEDIUM", "due_date": "2026-03-20", "status": "IN_PROGRESS", "completion_date": None, "created_at": now_iso},
        {"_id": "task-prj3-04", "project_id": "PRJ-2026-003", "milestone_id": "ms-prj3-03", "title": "Model 3D Quadrotor URDF in Gazebo", "description": "Construct aerodynamic model of F450 quadcopter with mounted sensors.", "assigned_student_id": "usr-stud-06", "assigned_student_name": "Neha Reddy", "priority": "LOW", "due_date": "2026-04-01", "status": "TODO", "completion_date": None, "created_at": now_iso}
    ])

    # PRJ-2026-004 Tasks
    all_tasks.extend([
        {"_id": "task-prj4-01", "project_id": "PRJ-2026-004", "milestone_id": "ms-prj4-01", "title": "Implement Scapy Modbus/TCP Packet Sniffer", "description": "Build asynchronous sniffer capturing Modbus function codes (01, 03, 05, 16).", "assigned_student_id": "usr-stud-07", "assigned_student_name": "Kavya Nair", "priority": "HIGH", "due_date": "2026-02-08", "status": "COMPLETED", "completion_date": "2026-02-07T18:00:00Z", "created_at": now_iso},
        {"_id": "task-prj4-02", "project_id": "PRJ-2026-004", "milestone_id": "ms-prj4-01", "title": "Parse DNP3 Outstation Status Flags", "description": "Extract application layer object group headers and timestamp variances.", "assigned_student_id": "usr-stud-08", "assigned_student_name": "Siddharth M", "priority": "MEDIUM", "due_date": "2026-02-10", "status": "COMPLETED", "completion_date": "2026-02-09T14:30:00Z", "created_at": now_iso},
        {"_id": "task-prj4-03", "project_id": "PRJ-2026-004", "milestone_id": "ms-prj4-02", "title": "Build PyTorch Geometric GCN Anomaly Detector", "description": "Construct 2-layer GCN model with ChebConv filters for topology anomaly detection.", "assigned_student_id": "usr-stud-07", "assigned_student_name": "Kavya Nair", "priority": "CRITICAL", "due_date": "2026-03-20", "status": "IN_PROGRESS", "completion_date": None, "created_at": now_iso},
        {"_id": "task-prj4-04", "project_id": "PRJ-2026-004", "milestone_id": "ms-prj4-03", "title": "Configure InfluxDB Telemetry Pipeline", "description": "Ingest device communication frequency matrices at 100ms intervals.", "assigned_student_id": "usr-stud-08", "assigned_student_name": "Siddharth M", "priority": "HIGH", "due_date": "2026-03-24", "status": "IN_PROGRESS", "completion_date": None, "created_at": now_iso},
        {"_id": "task-prj4-05", "project_id": "PRJ-2026-004", "milestone_id": "ms-prj4-04", "title": "Benchmark Detection Latency on Raspberry Pi 4", "description": "Evaluate GCN inference speed against simulated SCADA cycle deadlines.", "assigned_student_id": "usr-stud-07", "assigned_student_name": "Kavya Nair", "priority": "MEDIUM", "due_date": "2026-04-10", "status": "TODO", "completion_date": None, "created_at": now_iso}
    ])

    # PRJ-2026-005 Tasks
    all_tasks.extend([
        {"_id": "task-prj5-01", "project_id": "PRJ-2026-005", "milestone_id": "ms-prj5-01", "title": "Deploy RTSP Video Ingestion Pipeline on Edge Gateway", "description": "Configure GStreamer pipeline for RTSP streams from campus cameras.", "assigned_student_id": "usr-stud-05", "assigned_student_name": "Vikram Singh", "priority": "HIGH", "due_date": "2026-02-15", "status": "COMPLETED", "completion_date": "2026-02-14T16:00:00Z", "created_at": now_iso},
        {"_id": "task-prj5-02", "project_id": "PRJ-2026-005", "milestone_id": "ms-prj5-02", "title": "Annotate 1,500 Campus CCTV Video Frames with Roboflow", "description": "Label bounding boxes for pedestrians, bicycles, and unauthorized vehicles.", "assigned_student_id": "usr-stud-06", "assigned_student_name": "Neha Reddy", "priority": "HIGH", "due_date": "2026-03-10", "status": "IN_PROGRESS", "completion_date": None, "created_at": now_iso},
        {"_id": "task-prj5-03", "project_id": "PRJ-2026-005", "milestone_id": "ms-prj5-02", "title": "Fine-tune YOLOv8 Nano Architecture with Transfer Learning", "description": "Train on campus dataset and optimize INT8 quantization for Jetson Xavier NX.", "assigned_student_id": "usr-stud-05", "assigned_student_name": "Vikram Singh", "priority": "CRITICAL", "due_date": "2026-03-25", "status": "TODO", "completion_date": None, "created_at": now_iso},
        {"_id": "task-prj5-04", "project_id": "PRJ-2026-005", "milestone_id": "ms-prj5-03", "title": "Integrate DeepSORT Multi-Camera Re-identification Module", "description": "Implement feature embeddings matching for cross-camera trajectory tracking.", "assigned_student_id": "usr-stud-06", "assigned_student_name": "Neha Reddy", "priority": "MEDIUM", "due_date": "2026-04-05", "status": "TODO", "completion_date": None, "created_at": now_iso}
    ])

    # PRJ-2025-010 Tasks (All completed capstone benchmark)
    all_tasks.extend([
        {"_id": "task-prj10-01", "project_id": "PRJ-2025-010", "milestone_id": "ms-prj10-01", "title": "Market Mechanism & Order Matching Specification", "description": "Mathematical design of double-auction clearing prices and token rewards.", "assigned_student_id": "usr-stud-04", "assigned_student_name": "Ananya Iyer", "priority": "HIGH", "due_date": "2025-08-25", "status": "COMPLETED", "completion_date": "2025-08-25T14:00:00Z", "created_at": "2025-08-01T10:00:00Z"},
        {"_id": "task-prj10-02", "project_id": "PRJ-2025-010", "milestone_id": "ms-prj10-02", "title": "Solidity Smart Contract Automated Market Maker Engine", "description": "Implement constant product liquidity pool contract with reentrancy guards.", "assigned_student_id": "usr-stud-04", "assigned_student_name": "Ananya Iyer", "priority": "CRITICAL", "due_date": "2025-09-24", "status": "COMPLETED", "completion_date": "2025-09-24T18:00:00Z", "created_at": "2025-08-01T10:00:00Z"},
        {"_id": "task-prj10-03", "project_id": "PRJ-2025-010", "milestone_id": "ms-prj10-03", "title": "Modbus RTU to MQTT Smart Power Meter Bridge", "description": "Embedded Python service polling kilowatt-hour counters and publishing to broker.", "assigned_student_id": "usr-stud-03", "assigned_student_name": "Rohan Gupta", "priority": "MEDIUM", "due_date": "2025-10-22", "status": "COMPLETED", "completion_date": "2025-10-22T17:00:00Z", "created_at": "2025-08-01T10:00:00Z"},
        {"_id": "task-prj10-04", "project_id": "PRJ-2025-010", "milestone_id": "ms-prj10-04", "title": "Decentralized Liquidity Pool & Energy Token Settlement", "description": "Automated settlement of energy credits against simulated solar prosumers.", "assigned_student_id": "usr-stud-04", "assigned_student_name": "Ananya Iyer", "priority": "HIGH", "due_date": "2025-11-20", "status": "COMPLETED", "completion_date": "2025-11-20T19:30:00Z", "created_at": "2025-08-01T10:00:00Z"},
        {"_id": "task-prj10-05", "project_id": "PRJ-2025-010", "milestone_id": "ms-prj10-05", "title": "Simulate Grid Islanding & Distributed Fault Scenarios", "description": "Validate peer trading continuity during utility grid outages.", "assigned_student_id": "usr-stud-03", "assigned_student_name": "Rohan Gupta", "priority": "HIGH", "due_date": "2025-12-18", "status": "COMPLETED", "completion_date": "2025-12-18T16:00:00Z", "created_at": "2025-08-01T10:00:00Z"},
        {"_id": "task-prj10-06", "project_id": "PRJ-2025-010", "milestone_id": "ms-prj10-06", "title": "Final Capstone Thesis & Viva Voce Defense Artifacts", "description": "Publication of capstone report, test vectors, and contract verification on Etherscan.", "assigned_student_id": "usr-stud-04", "assigned_student_name": "Ananya Iyer", "priority": "CRITICAL", "due_date": "2026-01-08", "status": "COMPLETED", "completion_date": "2026-01-08T11:00:00Z", "created_at": "2025-08-01T10:00:00Z"}
    ])

    await db.tasks.insert_many(all_tasks)

    # 6. Submissions (Varied across Approved, Under Review/Submitted, and Rejected/Correction Requested)
    submissions_data = [
        # PRJ-2026-001 Submissions
        {
            "_id": "sub-01",
            "project_id": "PRJ-2026-001",
            "milestone_id": "ms-01",
            "version": 1,
            "title": "Milestone 1 Project Proposal & Literature Matrix",
            "notes": "Includes comparative study across 18 peer-reviewed IEEE papers.",
            "file_name": "PRJ-2026-001_Milestone_1_Proposal.pdf",
            "file_size_bytes": 1024 * 1024 * 2,
            "file_type": ".pdf",
            "file_url": "/api/v1/submissions/files/demo_proposal.pdf",
            "submitted_by": "usr-stud-01",
            "submitted_by_name": "Aarav Patel",
            "submission_date": "2026-01-28T16:20:00Z",
            "is_late": False,
            "late_by_days": 0,
            "timeliness_label": "ON TIME",
            "status": "Approved",
            "faculty_feedback": "Exemplary work on the background survey and motivation. Well documented.",
            "faculty_reviewed_by": "Dr. K. Sharma",
            "faculty_reviewed_at": "2026-01-30T11:00:00Z",
            "marks_awarded": 92.0,
            "created_at": now_iso
        },
        {
            "_id": "sub-02",
            "project_id": "PRJ-2026-001",
            "milestone_id": "ms-02",
            "version": 1,
            "title": "Milestone 2 SRS Document & Preprocessing Verification",
            "notes": "Includes data distribution graphs and anonymization pipeline.",
            "file_name": "PRJ-2026-001_Milestone_2_SRS.pdf",
            "file_size_bytes": 1024 * 1024 * 3,
            "file_type": ".pdf",
            "file_url": "/api/v1/submissions/files/demo_srs.pdf",
            "submitted_by": "usr-stud-02",
            "submitted_by_name": "Diya Sen",
            "submission_date": "2026-02-18T19:45:00Z",
            "is_late": False,
            "late_by_days": 0,
            "timeliness_label": "ON TIME",
            "status": "Approved",
            "faculty_feedback": "Dataset partitioning follows correct train-val-test ratios.",
            "faculty_reviewed_by": "Dr. K. Sharma",
            "faculty_reviewed_at": "2026-02-20T14:30:00Z",
            "marks_awarded": 88.0,
            "created_at": now_iso
        },
        {
            "_id": "sub-03",
            "project_id": "PRJ-2026-001",
            "milestone_id": "ms-03",
            "version": 1,
            "title": "Milestone 3 Architecture & Microservices Specification",
            "notes": "Detailed UML diagrams, security envelopes, and client authentication scheme.",
            "file_name": "PRJ-2026-001_Milestone_3_Design.pdf",
            "file_size_bytes": 1024 * 1024 * 4,
            "file_type": ".pdf",
            "file_url": "/api/v1/submissions/files/demo_architecture.pdf",
            "submitted_by": "usr-stud-01",
            "submitted_by_name": "Aarav Patel",
            "submission_date": "2026-03-14T22:10:00Z",
            "is_late": False,
            "late_by_days": 0,
            "timeliness_label": "ON TIME",
            "status": "Submitted",
            "faculty_feedback": None,
            "faculty_reviewed_by": None,
            "faculty_reviewed_at": None,
            "marks_awarded": None,
            "created_at": now_iso
        },

        # PRJ-2026-002 Submissions
        {
            "_id": "sub-prj2-01",
            "project_id": "PRJ-2026-002",
            "milestone_id": "ms-prj2-01",
            "version": 1,
            "title": "Milestone 1 Circuit Design & Mathematical Formulations",
            "notes": "Circom arithmetic constraint proofs with Groth16 curve parameters.",
            "file_name": "PRJ-2026-002_M1_Circuits.pdf",
            "file_size_bytes": 1024 * 1024 * 3,
            "file_type": ".pdf",
            "file_url": "/api/v1/submissions/files/zk_circuits.pdf",
            "submitted_by": "usr-stud-04",
            "submitted_by_name": "Ananya Iyer",
            "submission_date": "2026-02-03T11:00:00Z",
            "is_late": False,
            "late_by_days": 0,
            "timeliness_label": "ON TIME",
            "status": "Approved",
            "faculty_feedback": "Excellently formulated arithmetic circuits. Soundness bounds verified.",
            "faculty_reviewed_by": "Dr. Priya Nair",
            "faculty_reviewed_at": "2026-02-05T15:00:00Z",
            "marks_awarded": 90.0,
            "created_at": now_iso
        },
        {
            "_id": "sub-prj2-02",
            "project_id": "PRJ-2026-002",
            "milestone_id": "ms-prj2-02",
            "version": 1,
            "title": "Milestone 2 SRS & Cryptographic Security Proofs",
            "notes": "Aggregator batch proofs and security analysis against replay vulnerabilities.",
            "file_name": "PRJ-2026-002_M2_Security.pdf",
            "file_size_bytes": 1024 * 1024 * 2,
            "file_type": ".pdf",
            "file_url": "/api/v1/submissions/files/zk_security.pdf",
            "submitted_by": "usr-stud-05",
            "submitted_by_name": "Vikram Singh",
            "submission_date": "2026-02-23T14:30:00Z",
            "is_late": False,
            "late_by_days": 0,
            "timeliness_label": "ON TIME",
            "status": "Approved",
            "faculty_feedback": "Threat model addresses edge IoT constraints adequately.",
            "faculty_reviewed_by": "Dr. Priya Nair",
            "faculty_reviewed_at": "2026-02-25T11:15:00Z",
            "marks_awarded": 86.0,
            "created_at": now_iso
        },
        {
            "_id": "sub-prj2-03",
            "project_id": "PRJ-2026-002",
            "milestone_id": "ms-prj2-03",
            "version": 1,
            "title": "Milestone 3 Smart Contract Rollup Implementation",
            "notes": "Solidity Groth16 batch proof verifier and Sepolia testnet deployment logs.",
            "file_name": "PRJ-2026-002_M3_SmartContracts.zip",
            "file_size_bytes": 1024 * 1024 * 5,
            "file_type": ".zip",
            "file_url": "/api/v1/submissions/files/contracts.zip",
            "submitted_by": "usr-stud-04",
            "submitted_by_name": "Ananya Iyer",
            "submission_date": "2026-03-18T18:00:00Z",
            "is_late": False,
            "late_by_days": 0,
            "timeliness_label": "ON TIME",
            "status": "Submitted",
            "faculty_feedback": None,
            "faculty_reviewed_by": None,
            "faculty_reviewed_at": None,
            "marks_awarded": None,
            "created_at": now_iso
        },

        # PRJ-2026-003 Submission (Demonstrating REJECTED / CORRECTION REQUESTED)
        {
            "_id": "sub-prj3-01",
            "project_id": "PRJ-2026-003",
            "milestone_id": "ms-07",
            "version": 1,
            "title": "Milestone 1 Swarm Communication Protocol Draft",
            "notes": "Peer-to-peer ROS2 micro-DDS mesh network specification.",
            "file_name": "PRJ-2026-003_M1_Protocol.pdf",
            "file_size_bytes": 1024 * 1024 * 1,
            "file_type": ".pdf",
            "file_url": "/api/v1/submissions/files/drone_protocol.pdf",
            "submitted_by": "usr-stud-06",
            "submitted_by_name": "Neha Reddy",
            "submission_date": "2026-02-22T10:00:00Z",
            "is_late": True,
            "late_by_days": 12,
            "timeliness_label": "LATE BY 12 DAYS",
            "status": "Rejected",
            "faculty_feedback": "The proposed UDP broadcast approach will cause packet collisions in underground tunnels. Resubmit protocol design with micro-ROS peer-to-peer DDS discovery, QoS reliability profiles, and bandwidth constraint calculations.",
            "faculty_reviewed_by": "Dr. K. Sharma",
            "faculty_reviewed_at": "2026-02-24T16:00:00Z",
            "marks_awarded": 42.0,
            "created_at": now_iso
        },

        # PRJ-2026-004 Submissions
        {
            "_id": "sub-prj4-01",
            "project_id": "PRJ-2026-004",
            "milestone_id": "ms-prj4-01",
            "version": 1,
            "title": "Milestone 1 Modbus & DNP3 Parser Verification",
            "notes": "Full packet dissector implementation with PCAP validation.",
            "file_name": "PRJ-2026-004_M1_Parser.pdf",
            "file_size_bytes": 1024 * 1024 * 2,
            "file_type": ".pdf",
            "file_url": "/api/v1/submissions/files/parser_report.pdf",
            "submitted_by": "usr-stud-07",
            "submitted_by_name": "Kavya Nair",
            "submission_date": "2026-02-10T12:00:00Z",
            "is_late": False,
            "late_by_days": 0,
            "timeliness_label": "ON TIME",
            "status": "Approved",
            "faculty_feedback": "Parser successfully decodes industrial function codes with minimal overhead.",
            "faculty_reviewed_by": "Dr. K. Ranganathan",
            "faculty_reviewed_at": "2026-02-12T10:30:00Z",
            "marks_awarded": 85.0,
            "created_at": now_iso
        },
        {
            "_id": "sub-prj4-02",
            "project_id": "PRJ-2026-004",
            "milestone_id": "ms-prj4-02",
            "version": 1,
            "title": "Milestone 2 SCADA Topology Graph Formulation",
            "notes": "Graph construction pipeline and temporal edge matrix analysis.",
            "file_name": "PRJ-2026-004_M2_Graph.pdf",
            "file_size_bytes": 1024 * 1024 * 3,
            "file_type": ".pdf",
            "file_url": "/api/v1/submissions/files/scada_graph.pdf",
            "submitted_by": "usr-stud-08",
            "submitted_by_name": "Siddharth M",
            "submission_date": "2026-03-01T15:20:00Z",
            "is_late": False,
            "late_by_days": 0,
            "timeliness_label": "ON TIME",
            "status": "Approved",
            "faculty_feedback": "Adjacency matrix correctly captures message frequency anomalies.",
            "faculty_reviewed_by": "Dr. K. Ranganathan",
            "faculty_reviewed_at": "2026-03-02T16:00:00Z",
            "marks_awarded": 82.0,
            "created_at": now_iso
        },
        {
            "_id": "sub-prj4-03",
            "project_id": "PRJ-2026-004",
            "milestone_id": "ms-prj4-03",
            "version": 1,
            "title": "Milestone 3 GCN Intrusion Detection Prototype",
            "notes": "PyTorch Geometric implementation and classification results.",
            "file_name": "PRJ-2026-004_M3_GCN.pdf",
            "file_size_bytes": 1024 * 1024 * 4,
            "file_type": ".pdf",
            "file_url": "/api/v1/submissions/files/gcn_prototype.pdf",
            "submitted_by": "usr-stud-07",
            "submitted_by_name": "Kavya Nair",
            "submission_date": "2026-03-22T20:00:00Z",
            "is_late": False,
            "late_by_days": 0,
            "timeliness_label": "ON TIME",
            "status": "Submitted",
            "faculty_feedback": None,
            "faculty_reviewed_by": None,
            "faculty_reviewed_at": None,
            "marks_awarded": None,
            "created_at": now_iso
        },

        # PRJ-2026-005 Submission
        {
            "_id": "sub-prj5-01",
            "project_id": "PRJ-2026-005",
            "milestone_id": "ms-prj5-01",
            "version": 1,
            "title": "Milestone 1 Video Ingestion Architecture & RTSP Test Logs",
            "notes": "RTSP test latency measurements across 6 simulated campus camera nodes.",
            "file_name": "PRJ-2026-005_M1_RTSP_Report.pdf",
            "file_size_bytes": 1024 * 1024 * 2,
            "file_type": ".pdf",
            "file_url": "/api/v1/submissions/files/rtsp_report.pdf",
            "submitted_by": "usr-stud-05",
            "submitted_by_name": "Vikram Singh",
            "submission_date": "2026-02-16T15:00:00Z",
            "is_late": False,
            "late_by_days": 0,
            "timeliness_label": "ON TIME",
            "status": "Submitted",
            "faculty_feedback": None,
            "faculty_reviewed_by": None,
            "faculty_reviewed_at": None,
            "marks_awarded": None,
            "created_at": now_iso
        },

        # PRJ-2025-010 Submissions (Benchmark completed project with all phases approved)
        {
            "_id": "sub-prj10-01",
            "project_id": "PRJ-2025-010",
            "milestone_id": "ms-prj10-01",
            "version": 1,
            "title": "Milestone 1 Market Mechanism & Token Architecture",
            "notes": "IEEE paper submission and double-auction clearing model.",
            "file_name": "PRJ-2025-010_M1_MarketSpec.pdf",
            "file_size_bytes": 1024 * 1024 * 3,
            "file_type": ".pdf",
            "file_url": "/api/v1/submissions/files/energy_m1.pdf",
            "submitted_by": "usr-stud-04",
            "submitted_by_name": "Ananya Iyer",
            "submission_date": "2025-08-26T12:00:00Z",
            "is_late": False,
            "late_by_days": 0,
            "timeliness_label": "ON TIME",
            "status": "Approved",
            "faculty_feedback": "Market design is mathematically sound. Approved.",
            "faculty_reviewed_by": "Dr. Priya Nair",
            "faculty_reviewed_at": "2025-08-28T14:00:00Z",
            "marks_awarded": 94.0,
            "created_at": "2025-08-01T10:00:00Z"
        },
        {
            "_id": "sub-prj10-02",
            "project_id": "PRJ-2025-010",
            "milestone_id": "ms-prj10-02",
            "version": 1,
            "title": "Milestone 2 Smart Contract AMM Code & Test Coverage",
            "notes": "100% test coverage with Brownie and Hardhat test harnesses.",
            "file_name": "PRJ-2025-010_M2_AMM_Contracts.zip",
            "file_size_bytes": 1024 * 1024 * 4,
            "file_type": ".zip",
            "file_url": "/api/v1/submissions/files/energy_m2.zip",
            "submitted_by": "usr-stud-04",
            "submitted_by_name": "Ananya Iyer",
            "submission_date": "2025-09-25T16:00:00Z",
            "is_late": False,
            "late_by_days": 0,
            "timeliness_label": "ON TIME",
            "status": "Approved",
            "faculty_feedback": "Smart contract reentrancy tests passed all security benchmarks.",
            "faculty_reviewed_by": "Dr. Priya Nair",
            "faculty_reviewed_at": "2025-09-27T11:00:00Z",
            "marks_awarded": 95.0,
            "created_at": "2025-08-01T10:00:00Z"
        },
        {
            "_id": "sub-prj10-03",
            "project_id": "PRJ-2025-010",
            "milestone_id": "ms-prj10-03",
            "version": 1,
            "title": "Milestone 3 Modbus Smart Meter Bridge & MQTT Logs",
            "notes": "Hardware test bench logs for kWh counter polling.",
            "file_name": "PRJ-2025-010_M3_ModbusBridge.pdf",
            "file_size_bytes": 1024 * 1024 * 2,
            "file_type": ".pdf",
            "file_url": "/api/v1/submissions/files/energy_m3.pdf",
            "submitted_by": "usr-stud-03",
            "submitted_by_name": "Rohan Gupta",
            "submission_date": "2025-10-23T15:30:00Z",
            "is_late": False,
            "late_by_days": 0,
            "timeliness_label": "ON TIME",
            "status": "Approved",
            "faculty_feedback": "Hardware polling is robust under jitter. Approved.",
            "faculty_reviewed_by": "Dr. Priya Nair",
            "faculty_reviewed_at": "2025-10-25T16:20:00Z",
            "marks_awarded": 92.0,
            "created_at": "2025-08-01T10:00:00Z"
        },
        {
            "_id": "sub-prj10-04",
            "project_id": "PRJ-2025-010",
            "milestone_id": "ms-prj10-04",
            "version": 1,
            "title": "Milestone 4 Liquidity Pool Settlement & Gas Optimization",
            "notes": "Sepolia testnet transactions and gas consumption profiles.",
            "file_name": "PRJ-2025-010_M4_Settlement.pdf",
            "file_size_bytes": 1024 * 1024 * 3,
            "file_type": ".pdf",
            "file_url": "/api/v1/submissions/files/energy_m4.pdf",
            "submitted_by": "usr-stud-04",
            "submitted_by_name": "Ananya Iyer",
            "submission_date": "2025-11-21T18:00:00Z",
            "is_late": False,
            "late_by_days": 0,
            "timeliness_label": "ON TIME",
            "status": "Approved",
            "faculty_feedback": "Gas profiling optimized to under 120k gas per swap.",
            "faculty_reviewed_by": "Dr. Priya Nair",
            "faculty_reviewed_at": "2025-11-23T10:00:00Z",
            "marks_awarded": 96.0,
            "created_at": "2025-08-01T10:00:00Z"
        },
        {
            "_id": "sub-prj10-05",
            "project_id": "PRJ-2025-010",
            "milestone_id": "ms-prj10-05",
            "version": 1,
            "title": "Milestone 5 Grid Fault Injection Simulation Report",
            "notes": "Monte Carlo simulations across 10,000 fault injections.",
            "file_name": "PRJ-2025-010_M5_FaultSimulation.pdf",
            "file_size_bytes": 1024 * 1024 * 5,
            "file_type": ".pdf",
            "file_url": "/api/v1/submissions/files/energy_m5.pdf",
            "submitted_by": "usr-stud-03",
            "submitted_by_name": "Rohan Gupta",
            "submission_date": "2025-12-19T14:45:00Z",
            "is_late": False,
            "late_by_days": 0,
            "timeliness_label": "ON TIME",
            "status": "Approved",
            "faculty_feedback": "Thorough fault tolerance verification.",
            "faculty_reviewed_by": "Dr. Priya Nair",
            "faculty_reviewed_at": "2025-12-21T11:30:00Z",
            "marks_awarded": 93.0,
            "created_at": "2025-08-01T10:00:00Z"
        },
        {
            "_id": "sub-prj10-06",
            "project_id": "PRJ-2025-010",
            "milestone_id": "ms-prj10-06",
            "version": 1,
            "title": "Milestone 6 Final Capstone Thesis & Defense Presentation",
            "notes": "Full 120-page published thesis and viva voce slide deck.",
            "file_name": "PRJ-2025-010_Final_Thesis.pdf",
            "file_size_bytes": 1024 * 1024 * 12,
            "file_type": ".pdf",
            "file_url": "/api/v1/submissions/files/energy_thesis.pdf",
            "submitted_by": "usr-stud-04",
            "submitted_by_name": "Ananya Iyer",
            "submission_date": "2026-01-09T10:00:00Z",
            "is_late": False,
            "late_by_days": 0,
            "timeliness_label": "ON TIME",
            "status": "Approved",
            "faculty_feedback": "Outstanding capstone thesis. Recommended for institutional award. Approved with Distinction.",
            "faculty_reviewed_by": "Dr. Priya Nair",
            "faculty_reviewed_at": "2026-01-10T15:00:00Z",
            "marks_awarded": 98.0,
            "created_at": "2025-08-01T10:00:00Z"
        }
    ]
    await db.submissions.insert_many(submissions_data)

    # 7. Reviews (Full Review 0 through Review 6 lifecycle for all active projects)
    all_reviews = []
    
    def generate_review_lifecycle(p_code: str, p_title: str, guide_name: str, coordinator_name: str, hod_name: str, current_stage_num: int, r1_marks: float, student_evals: list):
        reviews = []
        
        # Review 0
        reviews.append({
            "_id": f"rev-{p_code}-s0",
            "project_id": p_code,
            "project_code": p_code,
            "project_title": p_title,
            "review_stage": 0,
            "review_type": "Review 0",
            "title": "Review 0: Project Title Selection & Proposal Defense",
            "scheduled_date": "2026-01-15T10:00:00Z",
            "scheduled_time": "10:00 AM",
            "venue": "Academic Portal & Department Committee Panel",
            "panel_members": [f"{coordinator_name} (Coordinator)", f"{hod_name} (HOD)"],
            "evaluation_criteria": ["Problem Definition & Novelty", "Proposed Solution Feasibility", "Domain & Scope Clarity", "Team Composition & Workload"],
            "scoring_breakdown": [
                {"name": "Technical Progress", "max_marks": 20.0, "awarded_marks": 18.0},
                {"name": "Documentation", "max_marks": 20.0, "awarded_marks": 17.0},
                {"name": "Implementation", "max_marks": 20.0, "awarded_marks": 16.0},
                {"name": "Testing", "max_marks": 20.0, "awarded_marks": 17.0},
                {"name": "Student Contribution", "max_marks": 20.0, "awarded_marks": 18.0}
            ],
            "status": "Approved",
            "max_marks": 100.0,
            "overall_marks": 86.0,
            "rating": "GOOD",
            "progress_percentage": 100.0,
            "completed_items": ["✓ Project Title Defense", "✓ Problem Statement Formulation", "✓ Team Member Role Allocation", "✓ Guide Confirmation"],
            "reviewer_comments": f"Capstone proposal vetted and approved by Department Project Review Committee. Review 1 unlocked.",
            "next_action": "Commence literature matrix compilation and prepare for Review 1.",
            "next_review_date": "2026-02-15T11:00:00Z",
            "overall_feedback": "Approved proposal for capstone execution.",
            "coordinator_approval_status": "APPROVED",
            "coordinator_comments": "Proposal approved for official registration.",
            "coordinator_decided_at": "2026-01-15T12:00:00Z",
            "coordinator_name": coordinator_name,
            "evaluated_by": coordinator_name,
            "evaluated_at": "2026-01-15T12:00:00Z",
            "notes": "Initial Proposal Stage - Mandatory Coordinator Signoff",
            "created_at": now_iso
        })

        # Review 1
        r1_status = "Completed" if current_stage_num >= 1 else "Scheduled"
        reviews.append({
            "_id": f"rev-{p_code}-s1",
            "project_id": p_code,
            "project_code": p_code,
            "project_title": p_title,
            "review_stage": 1,
            "review_type": "Review 1",
            "title": "Review 1: Literature Survey & Project Planning",
            "scheduled_date": "2026-02-15T11:00:00Z",
            "scheduled_time": "11:00 AM",
            "venue": "Smart Seminar Hall 101",
            "panel_members": [f"{guide_name} (Guide)", f"{coordinator_name} (Coordinator)"],
            "evaluation_criteria": ["Technical Progress", "Documentation", "Implementation", "Testing", "Student Contribution"],
            "scoring_breakdown": [
                {"name": "Technical Progress", "max_marks": 20.0, "awarded_marks": round(r1_marks * 0.2, 1)},
                {"name": "Documentation", "max_marks": 20.0, "awarded_marks": round(r1_marks * 0.2, 1)},
                {"name": "Implementation", "max_marks": 20.0, "awarded_marks": round(r1_marks * 0.2, 1)},
                {"name": "Testing", "max_marks": 20.0, "awarded_marks": round(r1_marks * 0.2, 1)},
                {"name": "Student Contribution", "max_marks": 20.0, "awarded_marks": round(r1_marks * 0.2, 1)}
            ],
            "status": r1_status,
            "max_marks": 100.0,
            "overall_marks": r1_marks if r1_status == "Completed" else None,
            "rating": "EXCELLENT" if r1_marks >= 85 else ("GOOD" if r1_marks >= 75 else "SATISFACTORY"),
            "progress_percentage": 78.0 if r1_status == "Completed" else 20.0,
            "completed_items": ["✓ Literature Survey (20+ IEEE Papers Reviewed)", "✓ Problem Formulation", "✓ Milestone Roadmaps"],
            "strengths": ["• Strong technical research foundation", "• Clear mathematical formulations"],
            "weaknesses": ["• Baseline simulation parameters require further justification"],
            "required_improvements": ["1. Submit updated architecture diagram before Review 2."],
            "reviewer_comments": f"Solid research foundation and problem formulation. Grade: {r1_marks}/100.",
            "next_action": "Submit SRS document and UML architecture blueprints before Review 2.",
            "next_review_date": "2026-03-25T10:00:00Z",
            "overall_feedback": "Review 1 completed. Proceed with system architecture.",
            "student_evaluations": student_evals,
            "evaluated_by": guide_name,
            "evaluated_at": "2026-02-15T12:30:00Z",
            "notes": "Review 1 evaluation complete.",
            "created_at": now_iso
        })

        # Review 2
        r2_status = "Scheduled" if current_stage_num == 2 else ("Completed" if current_stage_num > 2 else "Not Started")
        r2_marks = (r1_marks + 1.0) if current_stage_num > 2 else None
        reviews.append({
            "_id": f"rev-{p_code}-s2",
            "project_id": p_code,
            "project_code": p_code,
            "project_title": p_title,
            "review_stage": 2,
            "review_type": "Review 2",
            "title": "Review 2: System Analysis, Requirements & Architecture",
            "scheduled_date": "2026-03-25T10:00:00Z" if current_stage_num <= 2 else "2025-09-30T10:00:00Z",
            "scheduled_time": "10:00 AM",
            "venue": "CSE Project Lab 2",
            "panel_members": [f"{guide_name} (Guide)", f"{coordinator_name} (Coordinator)"],
            "evaluation_criteria": ["Technical Progress", "Documentation", "Implementation", "Testing", "Student Contribution"],
            "scoring_breakdown": [
                {"name": "Technical Progress", "max_marks": 20.0, "awarded_marks": round(r2_marks * 0.2, 1) if r2_marks else 0.0},
                {"name": "Documentation", "max_marks": 20.0, "awarded_marks": round(r2_marks * 0.2, 1) if r2_marks else 0.0},
                {"name": "Implementation", "max_marks": 20.0, "awarded_marks": round(r2_marks * 0.2, 1) if r2_marks else 0.0},
                {"name": "Testing", "max_marks": 20.0, "awarded_marks": round(r2_marks * 0.2, 1) if r2_marks else 0.0},
                {"name": "Student Contribution", "max_marks": 20.0, "awarded_marks": round(r2_marks * 0.2, 1) if r2_marks else 0.0}
            ],
            "status": r2_status,
            "max_marks": 100.0,
            "overall_marks": r2_marks,
            "rating": "EXCELLENT" if r2_marks and r2_marks >= 85 else ("GOOD" if r2_marks and r2_marks >= 75 else None),
            "progress_percentage": 100.0 if r2_status == "Completed" else (35.0 if r2_status == "Scheduled" else 0.0),
            "reviewer_comments": "Architecture and design approved." if r2_status == "Completed" else None,
            "student_evaluations": student_evals if r2_status == "Completed" else [],
            "evaluated_by": guide_name if r2_status == "Completed" else None,
            "evaluated_at": "2025-09-30T12:00:00Z" if r2_status == "Completed" else None,
            "notes": "Stage 2 evaluation complete." if r2_status == "Completed" else "Scheduled Review 2 defense for Phase 2 milestone.",
            "created_at": now_iso
        })

        # Reviews 3 through 6
        for stage, title, date in [
            (3, "Review 3: Implementation & Development Progress", "2026-04-10T14:00:00Z" if current_stage_num < 6 else "2025-10-31T14:00:00Z"),
            (4, "Review 4: Testing, Results & Validation", "2026-04-28T10:00:00Z" if current_stage_num < 6 else "2025-11-28T10:00:00Z"),
            (5, "Review 5: Final Implementation & Project Documentation", "2026-05-10T11:00:00Z" if current_stage_num < 6 else "2025-12-22T11:00:00Z"),
            (6, "Review 6: Final Review, Viva Voce & Capstone Completion", "2026-05-22T09:30:00Z" if current_stage_num < 6 else "2026-01-10T09:30:00Z")
        ]:
            r_status = "Completed" if current_stage_num >= stage else ("Scheduled" if current_stage_num == stage - 1 else "Not Started")
            r_marks = (r1_marks + (stage % 3)) if r_status == "Completed" else None
            reviews.append({
                "_id": f"rev-{p_code}-s{stage}",
                "project_id": p_code,
                "project_code": p_code,
                "project_title": p_title,
                "review_stage": stage,
                "review_type": f"Review {stage}",
                "title": title,
                "scheduled_date": date,
                "scheduled_time": "10:00 AM",
                "venue": "CSE Evaluation Hall",
                "panel_members": [f"{guide_name} (Guide)", f"{coordinator_name} (Coordinator)"],
                "evaluation_criteria": ["Technical Progress", "Documentation", "Implementation", "Testing", "Student Contribution"],
                "scoring_breakdown": [
                    {"name": "Technical Progress", "max_marks": 20.0, "awarded_marks": round(r_marks * 0.2, 1) if r_marks else 0.0},
                    {"name": "Documentation", "max_marks": 20.0, "awarded_marks": round(r_marks * 0.2, 1) if r_marks else 0.0},
                    {"name": "Implementation", "max_marks": 20.0, "awarded_marks": round(r_marks * 0.2, 1) if r_marks else 0.0},
                    {"name": "Testing", "max_marks": 20.0, "awarded_marks": round(r_marks * 0.2, 1) if r_marks else 0.0},
                    {"name": "Student Contribution", "max_marks": 20.0, "awarded_marks": round(r_marks * 0.2, 1) if r_marks else 0.0}
                ],
                "status": r_status,
                "max_marks": 100.0,
                "overall_marks": r_marks,
                "rating": "EXCELLENT" if r_marks and r_marks >= 85 else ("GOOD" if r_marks and r_marks >= 75 else None),
                "progress_percentage": 100.0 if r_status == "Completed" else 0.0,
                "reviewer_comments": f"Phase {stage} defense successfully passed with distinction." if r_status == "Completed" else None,
                "student_evaluations": student_evals if r_status == "Completed" else [],
                "evaluated_by": guide_name if r_status == "Completed" else None,
                "evaluated_at": date if r_status == "Completed" else None,
                "notes": f"Stage {stage} evaluation complete." if r_status == "Completed" else f"Stage {stage} defense pending.",
                "created_at": now_iso
            })

        return reviews

    # Generate reviews for PRJ-2026-001
    all_reviews.extend(generate_review_lifecycle(
        p_code="PRJ-2026-001",
        p_title="Vision Transformer & Federated Learning for Multi-Hospital Mammography Diagnosis",
        guide_name="Dr. K. Sharma",
        coordinator_name="Dr. Sneha Joshi",
        hod_name="Dr. V. Sundaram",
        current_stage_num=2,
        r1_marks=82.0,
        student_evals=[
            {"student_id": "usr-stud-01", "student_name": "Aarav Patel", "attendance": True, "marks": 85.0, "individual_feedback": "Strong command of federated aggregation mathematics.", "contribution_rating": "EXCELLENT"},
            {"student_id": "usr-stud-02", "student_name": "Diya Sen", "attendance": True, "marks": 81.0, "individual_feedback": "Good explanation of Swin Transformer patch partitions.", "contribution_rating": "GOOD"},
            {"student_id": "usr-stud-03", "student_name": "Rohan Gupta", "attendance": True, "marks": 80.0, "individual_feedback": "Well-prepared literature matrix and comparison tables.", "contribution_rating": "GOOD"}
        ]
    ))

    # Generate reviews for PRJ-2026-002
    all_reviews.extend(generate_review_lifecycle(
        p_code="PRJ-2026-002",
        p_title="Zero-Knowledge Rollup Layer-2 Protocol for High-Throughput Edge IoT Authentication",
        guide_name="Dr. Priya Nair",
        coordinator_name="Dr. Rajesh Verma",
        hod_name="Dr. Anita Sharma",
        current_stage_num=2,
        r1_marks=84.0,
        student_evals=[
            {"student_id": "usr-stud-04", "student_name": "Ananya Iyer", "attendance": True, "marks": 87.0, "individual_feedback": "Comprehensive mathematical formulation of Circom circuits.", "contribution_rating": "EXCELLENT"},
            {"student_id": "usr-stud-05", "student_name": "Vikram Singh", "attendance": True, "marks": 81.0, "individual_feedback": "Clear explanation of Groth16 trusted setup ceremony.", "contribution_rating": "GOOD"}
        ]
    ))

    # Generate reviews for PRJ-2026-003
    all_reviews.extend(generate_review_lifecycle(
        p_code="PRJ-2026-003",
        p_title="Autonomous Drone Swarm Navigation in GPS-Denied Environments using Edge SLAM",
        guide_name="Dr. K. Sharma",
        coordinator_name="Dr. Sneha Joshi",
        hod_name="Dr. V. Sundaram",
        current_stage_num=1,
        r1_marks=45.0,
        student_evals=[
            {"student_id": "usr-stud-06", "student_name": "Neha Reddy", "attendance": True, "marks": 45.0, "individual_feedback": "Overdue deliverables; address UDP mesh vulnerabilities.", "contribution_rating": "NEEDS_IMPROVEMENT"},
            {"student_id": "usr-stud-02", "student_name": "Diya Sen", "attendance": True, "marks": 50.0, "individual_feedback": "Fast-DDS integration requires active benchmarking.", "contribution_rating": "SATISFACTORY"}
        ]
    ))

    # Generate reviews for PRJ-2026-004
    all_reviews.extend(generate_review_lifecycle(
        p_code="PRJ-2026-004",
        p_title="Adaptive Edge-AI Intrusion Detection System for Critical Industrial SCADA Infrastructure",
        guide_name="Dr. K. Ranganathan",
        coordinator_name="Dr. Rajesh Verma",
        hod_name="Dr. Anita Sharma",
        current_stage_num=2,
        r1_marks=79.0,
        student_evals=[
            {"student_id": "usr-stud-07", "student_name": "Kavya Nair", "attendance": True, "marks": 81.0, "individual_feedback": "Scapy packet parser works seamlessly.", "contribution_rating": "GOOD"},
            {"student_id": "usr-stud-08", "student_name": "Siddharth M", "attendance": True, "marks": 77.0, "individual_feedback": "SCADA topology graph representation well defined.", "contribution_rating": "SATISFACTORY"}
        ]
    ))

    # Generate reviews for PRJ-2026-005
    all_reviews.extend(generate_review_lifecycle(
        p_code="PRJ-2026-005",
        p_title="Smart Campus Edge Surveillance & Autonomous Anomaly Detection",
        guide_name="Dr. Priya Nair",
        coordinator_name="Dr. Rajesh Verma",
        hod_name="Dr. Anita Sharma",
        current_stage_num=1,
        r1_marks=78.0,
        student_evals=[
            {"student_id": "usr-stud-05", "student_name": "Vikram Singh", "attendance": True, "marks": 78.0, "individual_feedback": "RTSP streaming setup verified.", "contribution_rating": "GOOD"},
            {"student_id": "usr-stud-06", "student_name": "Neha Reddy", "attendance": True, "marks": 78.0, "individual_feedback": "Good initial dataset preparation.", "contribution_rating": "GOOD"}
        ]
    ))

    # Generate reviews for PRJ-2025-010 (Completed Benchmark Project)
    all_reviews.extend(generate_review_lifecycle(
        p_code="PRJ-2025-010",
        p_title="Decentralized Energy Trading Microgrid with Automated Smart Contracts",
        guide_name="Dr. Priya Nair",
        coordinator_name="Dr. Rajesh Verma",
        hod_name="Dr. Anita Sharma",
        current_stage_num=6,
        r1_marks=94.0,
        student_evals=[
            {"student_id": "usr-stud-04", "student_name": "Ananya Iyer", "attendance": True, "marks": 96.0, "individual_feedback": "Exceptional smart contract AMM implementation and mathematical proofs.", "contribution_rating": "EXCELLENT"},
            {"student_id": "usr-stud-03", "student_name": "Rohan Gupta", "attendance": True, "marks": 92.0, "individual_feedback": "Solid Modbus telemetry pipeline and fault simulation framework.", "contribution_rating": "EXCELLENT"}
        ]
    ))

    await db.reviews.insert_many(all_reviews)

    # 8. Git Activity Seed
    git_activity_data = [
        {
            "_id": "git-01",
            "project_id": "PRJ-2026-001",
            "connected": True,
            "repo_url": "https://github.com/pulse-team/federated-privacy-net",
            "owner": "pulse-team",
            "repo": "federated-privacy-net",
            "commit_count": 42,
            "pull_requests_count": 8,
            "open_issues_count": 3,
            "days_since_last_commit": 1,
            "contributors": {
                "usr-stud-01": {"commits": 22, "prs": 5, "issues": 2, "last_commit_days_ago": 1, "name": "Aarav Patel", "student_name": "Aarav Patel", "student_id": "usr-stud-01"},
                "usr-stud-02": {"commits": 16, "prs": 3, "issues": 1, "last_commit_days_ago": 2, "name": "Diya Sen", "student_name": "Diya Sen", "student_id": "usr-stud-02"},
                "usr-stud-03": {"commits": 4, "prs": 0, "issues": 0, "last_commit_days_ago": 6, "name": "Rohan Gupta", "student_name": "Rohan Gupta", "student_id": "usr-stud-03"}
            },
            "recent_commits": [
                {"sha": "8f3a1b2", "message": "feat: implement flower differential privacy clipping hook", "author": "Aarav Patel", "date": "2026-03-11T14:30:00Z"},
                {"sha": "c2b4d9e", "message": "feat: add swin transformer patch partitioning step", "author": "Diya Sen", "date": "2026-03-10T18:22:00Z"},
                {"sha": "4a5c9f1", "message": "docs: update dataset preprocessing instructions", "author": "Rohan Gupta", "date": "2026-03-08T11:15:00Z"}
            ],
            "last_synced_at": now_iso
        },
        {
            "_id": "git-02",
            "project_id": "PRJ-2026-002",
            "connected": True,
            "repo_url": "https://github.com/pulse-team/zk-iot-rollup",
            "owner": "pulse-team",
            "repo": "zk-iot-rollup",
            "commit_count": 38,
            "pull_requests_count": 6,
            "open_issues_count": 2,
            "days_since_last_commit": 2,
            "contributors": {
                "usr-stud-04": {"commits": 24, "prs": 4, "issues": 1, "last_commit_days_ago": 2, "name": "Ananya Iyer", "student_name": "Ananya Iyer", "student_id": "usr-stud-04"},
                "usr-stud-05": {"commits": 14, "prs": 2, "issues": 1, "last_commit_days_ago": 3, "name": "Vikram Singh", "student_name": "Vikram Singh", "student_id": "usr-stud-05"}
            },
            "recent_commits": [
                {"sha": "f7a2d1e", "message": "feat: optimize Groth16 batch proof verification gas cost", "author": "Ananya Iyer", "date": "2026-03-17T11:45:00Z"},
                {"sha": "e3b9c4a", "message": "feat: add ESP32 hardware attestation driver", "author": "Vikram Singh", "date": "2026-03-16T15:20:00Z"}
            ],
            "last_synced_at": now_iso
        },
        {
            "_id": "git-03",
            "project_id": "PRJ-2026-003",
            "connected": True,
            "repo_url": "https://github.com/pulse-team/drone-swarm-slam",
            "owner": "pulse-team",
            "repo": "drone-swarm-slam",
            "commit_count": 3,
            "pull_requests_count": 0,
            "open_issues_count": 5,
            "days_since_last_commit": 18,
            "contributors": {
                "usr-stud-06": {"commits": 3, "prs": 0, "issues": 1, "last_commit_days_ago": 18, "name": "Neha Reddy", "student_name": "Neha Reddy", "student_id": "usr-stud-06"},
                "usr-stud-02": {"commits": 0, "prs": 0, "issues": 0, "last_commit_days_ago": 99, "name": "Diya Sen", "student_name": "Diya Sen", "student_id": "usr-stud-02"}
            },
            "recent_commits": [
                {"sha": "1a2b3c4", "message": "initial commit of drone control script", "author": "Neha Reddy", "date": "2026-02-22T09:00:00Z"}
            ],
            "last_synced_at": now_iso
        },
        {
            "_id": "git-04",
            "project_id": "PRJ-2026-004",
            "connected": True,
            "repo_url": "https://github.com/pulse-team/scada-edge-ids",
            "owner": "pulse-team",
            "repo": "scada-edge-ids",
            "commit_count": 24,
            "pull_requests_count": 3,
            "open_issues_count": 1,
            "days_since_last_commit": 3,
            "contributors": {
                "usr-stud-07": {"commits": 15, "prs": 2, "issues": 1, "last_commit_days_ago": 3, "name": "Kavya Nair", "student_name": "Kavya Nair", "student_id": "usr-stud-07"},
                "usr-stud-08": {"commits": 9, "prs": 1, "issues": 0, "last_commit_days_ago": 4, "name": "Siddharth M", "student_name": "Siddharth M", "student_id": "usr-stud-08"}
            },
            "recent_commits": [
                {"sha": "7b8c9d0", "message": "feat: integrate PyTorch Geometric GCN layer with Scapy sniffer", "author": "Kavya Nair", "date": "2026-03-21T16:10:00Z"},
                {"sha": "6a5b4c3", "message": "feat: parse Modbus function 16 holding registers", "author": "Siddharth M", "date": "2026-03-19T12:00:00Z"}
            ],
            "last_synced_at": now_iso
        },
        {
            "_id": "git-05",
            "project_id": "PRJ-2026-005",
            "connected": True,
            "repo_url": "https://github.com/pulse-team/campus-edge-surveillance",
            "owner": "pulse-team",
            "repo": "campus-edge-surveillance",
            "commit_count": 14,
            "pull_requests_count": 2,
            "open_issues_count": 1,
            "days_since_last_commit": 2,
            "contributors": {
                "usr-stud-05": {"commits": 9, "prs": 1, "issues": 1, "last_commit_days_ago": 2, "name": "Vikram Singh", "student_name": "Vikram Singh", "student_id": "usr-stud-05"},
                "usr-stud-06": {"commits": 5, "prs": 1, "issues": 0, "last_commit_days_ago": 4, "name": "Neha Reddy", "student_name": "Neha Reddy", "student_id": "usr-stud-06"}
            },
            "recent_commits": [
                {"sha": "3e4f5a6", "message": "feat: rtsp video ingestion stream wrapper", "author": "Vikram Singh", "date": "2026-02-14T15:20:00Z"},
                {"sha": "7b8c9d1", "message": "dataset: initial campus cctv frame annotations", "author": "Neha Reddy", "date": "2026-02-12T11:00:00Z"}
            ],
            "last_synced_at": now_iso
        },
        {
            "_id": "git-06",
            "project_id": "PRJ-2025-010",
            "connected": True,
            "repo_url": "https://github.com/pulse-team/p2p-microgrid-exchange",
            "owner": "pulse-team",
            "repo": "p2p-microgrid-exchange",
            "commit_count": 56,
            "pull_requests_count": 12,
            "open_issues_count": 0,
            "days_since_last_commit": 75,
            "contributors": {
                "usr-stud-04": {"commits": 34, "prs": 7, "issues": 0, "last_commit_days_ago": 75, "name": "Ananya Iyer", "student_name": "Ananya Iyer", "student_id": "usr-stud-04"},
                "usr-stud-03": {"commits": 22, "prs": 5, "issues": 0, "last_commit_days_ago": 76, "name": "Rohan Gupta", "student_name": "Rohan Gupta", "student_id": "usr-stud-03"}
            },
            "recent_commits": [
                {"sha": "5c6d7e8", "message": "feat: finalize smart contract automated market maker liquidity pool", "author": "Ananya Iyer", "date": "2026-01-07T14:30:00Z"},
                {"sha": "9a0b1c2", "message": "test: grid fault simulation stress test suite", "author": "Rohan Gupta", "date": "2026-01-06T18:15:00Z"}
            ],
            "last_synced_at": now_iso
        }
    ]
    await db.git_activity.insert_many(git_activity_data)

    # 9. Compute Real AI Health Scores
    for p in projects_data:
        p_code = p["project_id"]
        p_milestones = [m for m in all_milestones if m["project_id"] == p_code]
        p_tasks = [t for t in all_tasks if t["project_id"] == p_code]
        p_subs = [s for s in submissions_data if s["project_id"] == p_code]
        p_revs = [r for r in all_reviews if r["project_id"] == p_code]
        p_git = next((g for g in git_activity_data if g["project_id"] == p_code), {})
        
        feedbacks = []
        for m in p_milestones:
            if m.get("faculty_score") is not None:
                feedbacks.append({"score": float(m["faculty_score"]), "comment": m.get("faculty_feedback")})

        health_res = health_engine.calculate_health(
            project_id=p_code,
            milestones=p_milestones,
            tasks=p_tasks,
            submissions=p_subs,
            reviews=p_revs,
            git_data=p_git,
            feedbacks=feedbacks
        )
        await db.health_scores.insert_one(health_res.model_dump())

    # 10. Notifications
    notifications_data = [
        {
            "_id": "notif-01",
            "recipient_id": "usr-stud-01",
            "title": "Review 2 Scheduled",
            "message": "Phase 2 Mid-term review has been scheduled for March 25, 2026 in CSE Project Lab 2.",
            "notification_type": "Review Scheduled",
            "project_id": "PRJ-2026-001",
            "link": "/projects/PRJ-2026-001?tab=reviews",
            "is_read": False,
            "created_at": (now_dt - timedelta(hours=3)).isoformat()
        },
        {
            "_id": "notif-02",
            "recipient_id": "usr-stud-01",
            "title": "Milestone 1 Feedback Published",
            "message": "Dr. K. Sharma reviewed and approved Milestone 1. Marks awarded: 92/100.",
            "notification_type": "Submission Reviewed",
            "project_id": "PRJ-2026-001",
            "link": "/projects/PRJ-2026-001?tab=milestones",
            "is_read": True,
            "created_at": (now_dt - timedelta(days=2)).isoformat()
        },
        {
            "_id": "notif-03",
            "recipient_id": "usr-coord-01",
            "title": "At-Risk Project Alert",
            "message": "PRJ-2026-003 (Drone Swarm Navigation) health dropped to 38/100 due to overdue milestones and inactive repository.",
            "notification_type": "Project Became At Risk",
            "project_id": "PRJ-2026-003",
            "link": "/projects/PRJ-2026-003?tab=health",
            "is_read": False,
            "created_at": (now_dt - timedelta(hours=5)).isoformat()
        },
        {
            "_id": "notif-04",
            "recipient_id": "usr-guide-01",
            "title": "New Deliverable Uploaded",
            "message": "Team Synapse AI uploaded Milestone 3 Architecture & Microservices Specification.",
            "notification_type": "Submission Received",
            "project_id": "PRJ-2026-001",
            "link": "/projects/PRJ-2026-001?tab=submissions",
            "is_read": False,
            "created_at": (now_dt - timedelta(hours=1)).isoformat()
        },
        {
            "_id": "notif-05",
            "recipient_id": "usr-stud-06",
            "title": "Correction Requested on Milestone 1 Deliverable",
            "message": "Dr. K. Sharma evaluated your Milestone 1 submission: Rejected (Corrections Requested). Marks: 42/100. Please revise UDP broadcast topology.",
            "notification_type": "Submission Reviewed",
            "project_id": "PRJ-2026-003",
            "link": "/projects/PRJ-2026-003?tab=submissions",
            "is_read": False,
            "created_at": (now_dt - timedelta(hours=6)).isoformat()
        },
        {
            "_id": "notif-06",
            "recipient_id": "usr-stud-04",
            "title": "Review 1 Completed (Score: 84/100)",
            "message": "Review 1 Literature Survey defense successfully evaluated by Dr. Priya Nair with Grade: GOOD.",
            "notification_type": "Review Completed",
            "project_id": "PRJ-2026-002",
            "link": "/projects/PRJ-2026-002?tab=reviews",
            "is_read": False,
            "created_at": (now_dt - timedelta(days=1)).isoformat()
        },
        {
            "_id": "notif-07",
            "recipient_id": "usr-guide-02",
            "title": "New Deliverable Uploaded",
            "message": "Team ZeroTrust uploaded Milestone 3 Smart Contract Rollup Implementation.",
            "notification_type": "Submission Received",
            "project_id": "PRJ-2026-002",
            "link": "/projects/PRJ-2026-002?tab=submissions",
            "is_read": False,
            "created_at": (now_dt - timedelta(hours=2)).isoformat()
        }
    ]
    await db.notifications.insert_many(notifications_data)

    # 11. Activity History (audit_logs)
    audit_logs_data = [
        {"_id": "act-01", "project_id": "PRJ-2026-001", "event_type": "PROJECT_CREATED", "description": "Project initialized: Vision Transformer & Federated Learning for Multi-Hospital Mammography Diagnosis", "user_name": "Aarav Patel", "user_role": "STUDENT", "timestamp": "2026-01-10T09:00:00Z"},
        {"_id": "act-02", "project_id": "PRJ-2026-001", "event_type": "COORDINATOR_APPROVED", "description": "Coordinator Dr. Sneha Joshi validated and approved Review 0 proposal. Review 1 unlocked.", "user_name": "Dr. Sneha Joshi", "user_role": "COORDINATOR", "timestamp": "2026-01-15T12:00:00Z"},
        {"_id": "act-03", "project_id": "PRJ-2026-001", "event_type": "GUIDE_ASSIGNED", "description": "Dr. K. Sharma (AI/ML Domain Lead) assigned as Faculty Project Guide.", "user_name": "Dr. Sneha Joshi", "user_role": "COORDINATOR", "timestamp": "2026-01-16T10:30:00Z"},
        {"_id": "act-04", "project_id": "PRJ-2026-001", "event_type": "REVIEW_COMPLETED", "description": "Guide Dr. K. Sharma completed Review 1 evaluation. Score: 82/100 (Rating: GOOD).", "user_name": "Dr. K. Sharma", "user_role": "PROJECT_GUIDE", "timestamp": "2026-02-15T12:30:00Z"},
        {"_id": "act-05", "project_id": "PRJ-2026-002", "event_type": "PROJECT_CREATED", "description": "Project initialized: Zero-Knowledge Rollup Layer-2 Protocol for High-Throughput Edge IoT Authentication", "user_name": "Ananya Iyer", "user_role": "STUDENT", "timestamp": "2026-01-12T09:00:00Z"},
        {"_id": "act-06", "project_id": "PRJ-2026-002", "event_type": "REVIEW_COMPLETED", "description": "Guide Dr. Priya Nair completed Review 1 evaluation. Score: 84/100 (Rating: GOOD).", "user_name": "Dr. Priya Nair", "user_role": "PROJECT_GUIDE", "timestamp": "2026-02-15T14:30:00Z"},
        {"_id": "act-07", "project_id": "PRJ-2026-003", "event_type": "SUBMISSION_REVIEWED", "description": "Faculty Dr. K. Sharma requested corrections on Milestone 1 deliverable: Rejected (Score: 42/100).", "user_name": "Dr. K. Sharma", "user_role": "PROJECT_GUIDE", "timestamp": "2026-02-24T16:00:00Z"},
        {"_id": "act-08", "project_id": "PRJ-2026-004", "event_type": "REVIEW_COMPLETED", "description": "Guide Dr. K. Ranganathan evaluated Review 1. Score: 79/100 (Rating: GOOD).", "user_name": "Dr. K. Ranganathan", "user_role": "PROJECT_GUIDE", "timestamp": "2026-02-15T16:00:00Z"},
        {"_id": "act-09", "project_id": "PRJ-2026-005", "event_type": "SUBMISSION_RECEIVED", "description": "Vikram Singh submitted Milestone 1 Video Ingestion Architecture & RTSP Test Logs.", "user_name": "Vikram Singh", "user_role": "STUDENT", "timestamp": "2026-02-16T15:00:00Z"},
        {"_id": "act-10", "project_id": "PRJ-2025-010", "event_type": "PROJECT_COMPLETED", "description": "Capstone finalized and published with Honors. Viva Voce Score: 98/100.", "user_name": "Dr. Anita Sharma", "user_role": "HOD", "timestamp": "2026-01-10T16:00:00Z"}
    ]
    await db.audit_logs.insert_many(audit_logs_data)

    logger.info("MongoDB seed successfully completed with complete realistic department project data!")

if __name__ == "__main__":
    import asyncio
    from app.db.mongodb import connect_to_mongo, close_mongo_connection
    async def run():
        await connect_to_mongo()
        await seed_database(force_refresh=True)
        await close_mongo_connection()
    asyncio.run(run())
