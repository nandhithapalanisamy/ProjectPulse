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
    """
    db = get_database()
    users_coll = db.users
    existing_users = await users_coll.count_documents({})
    
    if existing_users > 0 and not force_refresh:
        logger.info(f"Database already populated with {existing_users} users. Skipping seed.")
        return

    logger.info("Seeding realistic department project management data into MongoDB...")

    # Clear existing collections if refresh requested
    collections = ["users", "projects", "teams", "milestones", "tasks", "submissions", "reviews", "git_activity", "health_scores", "notifications", "audit_logs"]
    for c_name in collections:
        await db[c_name].delete_many({})

    # 1. Users
    pw_hash = get_password_hash("Pulse@123")
    
    users_data = [
        {
            "_id": "usr-admin-01",
            "email": "admin@pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Dr. Anita Sharma",
            "role": UserRole.DEPARTMENT_ADMIN.value,
            "department": "Computer Science & Engineering",
            "designation": "Professor & Head of Department",
            "phone": "+91 98410 11001",
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "usr-coord-01",
            "email": "coordinator@pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Dr. Rajesh Verma",
            "role": UserRole.COORDINATOR.value,
            "department": "Computer Science & Engineering",
            "designation": "Associate Professor & Capstone Coordinator",
            "phone": "+91 98410 11002",
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "usr-guide-01",
            "email": "guide.sharma@pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Dr. K. Sharma",
            "role": UserRole.PROJECT_GUIDE.value,
            "department": "Artificial Intelligence & Data Science",
            "designation": "Professor (AI/ML Domain Lead)",
            "phone": "+91 98410 11003",
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "usr-guide-02",
            "email": "guide.priya@pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Dr. Priya Nair",
            "role": UserRole.PROJECT_GUIDE.value,
            "department": "Computer Science & Engineering",
            "designation": "Associate Professor (Systems & Security)",
            "phone": "+91 98410 11004",
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "usr-stud-01",
            "email": "aarav.patel@student.pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Aarav Patel",
            "role": UserRole.STUDENT.value,
            "department": "Computer Science & Engineering",
            "roll_number": "22CS0101",
            "phone": "+91 98410 22001",
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "usr-stud-02",
            "email": "diya.sen@student.pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Diya Sen",
            "role": UserRole.STUDENT.value,
            "department": "Computer Science & Engineering",
            "roll_number": "22CS0102",
            "phone": "+91 98410 22002",
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "usr-stud-03",
            "email": "rohan.gupta@student.pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Rohan Gupta",
            "role": UserRole.STUDENT.value,
            "department": "Computer Science & Engineering",
            "roll_number": "22CS0103",
            "phone": "+91 98410 22003",
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "usr-stud-04",
            "email": "ananya.iyer@student.pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Ananya Iyer",
            "role": UserRole.STUDENT.value,
            "department": "Artificial Intelligence & Data Science",
            "roll_number": "22AI0201",
            "phone": "+91 98410 22004",
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "usr-stud-05",
            "email": "vikram.singh@student.pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Vikram Singh",
            "role": UserRole.STUDENT.value,
            "department": "Artificial Intelligence & Data Science",
            "roll_number": "22AI0202",
            "phone": "+91 98410 22005",
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "usr-stud-06",
            "email": "neha.reddy@student.pulse.edu",
            "hashed_password": pw_hash,
            "full_name": "Neha Reddy",
            "role": UserRole.STUDENT.value,
            "department": "Computer Science & Engineering",
            "roll_number": "22CS0106",
            "phone": "+91 98410 22006",
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat()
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
            "academic_year": "2025-2026",
            "semester": 8,
            "project_type": "Final Year Capstone",
            "repository_url": "https://github.com/torvalds/linux", # Real public repo for live tests
            "start_date": "2026-01-10",
            "expected_completion_date": "2026-05-15",
            "status": "In Progress",
            "guide_id": "usr-guide-01",
            "guide_name": "Dr. K. Sharma",
            "coordinator_id": "usr-coord-01",
            "coordinator_name": "Dr. Rajesh Verma",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "prj-2026-002",
            "project_id": "PRJ-2026-002",
            "title": "Zero-Knowledge Rollup Layer-2 Protocol for High-Throughput Edge IoT Authentication",
            "description": "Cryptographic zk-SNARK rollup framework aggregating batch device attestations off-chain with succint on-chain verification for smart-city IoT edge nodes.",
            "domain": "Cybersecurity & Blockchain",
            "academic_year": "2025-2026",
            "semester": 8,
            "project_type": "Final Year Capstone",
            "repository_url": "https://github.com/ethereum/go-ethereum",
            "start_date": "2026-01-12",
            "expected_completion_date": "2026-05-20",
            "status": "In Progress",
            "guide_id": "usr-guide-02",
            "guide_name": "Dr. Priya Nair",
            "coordinator_id": "usr-coord-01",
            "coordinator_name": "Dr. Rajesh Verma",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "prj-2026-003",
            "project_id": "PRJ-2026-003",
            "title": "Autonomous Drone Swarm Navigation in GPS-Denied Environments using Edge SLAM",
            "description": "Visual-inertial simultaneous localization and mapping (SLAM) running on embedded Jetson microcontrollers with decentralized consensus for disaster relief search-and-rescue.",
            "domain": "Robotics & Edge AI",
            "academic_year": "2025-2026",
            "semester": 8,
            "project_type": "Final Year Capstone",
            "repository_url": "https://github.com/facebook/react",
            "start_date": "2026-01-15",
            "expected_completion_date": "2026-05-25",
            "status": "At Risk",
            "guide_id": "usr-guide-01",
            "guide_name": "Dr. K. Sharma",
            "coordinator_id": "usr-coord-01",
            "coordinator_name": "Dr. Rajesh Verma",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "prj-2026-004",
            "project_id": "PRJ-2026-004",
            "title": "Adaptive Edge-AI Intrusion Detection System for Critical Industrial SCADA Infrastructure",
            "description": "Real-time anomaly detection engine analyzing Modbus/DNP3 industrial protocols utilizing lightweight graph convolutional neural networks.",
            "domain": "Cybersecurity & Networks",
            "academic_year": "2025-2026",
            "semester": 8,
            "project_type": "Research Project",
            "repository_url": "https://github.com/psf/requests",
            "start_date": "2026-01-18",
            "expected_completion_date": "2026-05-18",
            "status": "In Progress",
            "guide_id": "usr-guide-02",
            "guide_name": "Dr. Priya Nair",
            "coordinator_id": "usr-coord-01",
            "coordinator_name": "Dr. Rajesh Verma",
            "created_at": datetime.now(timezone.utc).isoformat()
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
                {
                    "student_id": "usr-stud-01",
                    "student_name": "Aarav Patel",
                    "student_email": "aarav.patel@student.pulse.edu",
                    "roll_number": "22CS0101",
                    "role": "Team Leader",
                    "joined_at": "2026-01-10T10:00:00Z"
                },
                {
                    "student_id": "usr-stud-02",
                    "student_name": "Diya Sen",
                    "student_email": "diya.sen@student.pulse.edu",
                    "roll_number": "22CS0102",
                    "role": "Developer",
                    "joined_at": "2026-01-10T10:00:00Z"
                },
                {
                    "student_id": "usr-stud-03",
                    "student_name": "Rohan Gupta",
                    "student_email": "rohan.gupta@student.pulse.edu",
                    "roll_number": "22CS0103",
                    "role": "Research",
                    "joined_at": "2026-01-10T10:00:00Z"
                }
            ],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "team-02",
            "project_id": "PRJ-2026-002",
            "name": "Team ZeroTrust",
            "members": [
                {
                    "student_id": "usr-stud-04",
                    "student_name": "Ananya Iyer",
                    "student_email": "ananya.iyer@student.pulse.edu",
                    "roll_number": "22AI0201",
                    "role": "Team Leader",
                    "joined_at": "2026-01-12T10:00:00Z"
                },
                {
                    "student_id": "usr-stud-05",
                    "student_name": "Vikram Singh",
                    "student_email": "vikram.singh@student.pulse.edu",
                    "roll_number": "22AI0202",
                    "role": "Developer",
                    "joined_at": "2026-01-12T10:00:00Z"
                }
            ],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "team-03",
            "project_id": "PRJ-2026-003",
            "name": "Team AeroSwarm",
            "members": [
                {
                    "student_id": "usr-stud-06",
                    "student_name": "Neha Reddy",
                    "student_email": "neha.reddy@student.pulse.edu",
                    "roll_number": "22CS0106",
                    "role": "Team Leader",
                    "joined_at": "2026-01-15T10:00:00Z"
                },
                {
                    "student_id": "usr-stud-02",
                    "student_name": "Diya Sen",
                    "student_email": "diya.sen@student.pulse.edu",
                    "roll_number": "22CS0102",
                    "role": "Developer",
                    "joined_at": "2026-01-15T10:00:00Z"
                }
            ],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    ]
    await db.teams.insert_many(teams_data)

    # 4. Milestones for PRJ-2026-001
    milestones_p1 = [
        {
            "_id": "ms-01",
            "project_id": "PRJ-2026-001",
            "title": "Milestone 1: Problem Definition & Literature Survey",
            "description": "Comprehensive comparative study of existing Vision Transformer backbones (Swin-T vs ViT) on INbreast & CBIS-DDSM datasets.",
            "start_date": "2026-01-15",
            "due_date": "2026-01-30",
            "order_index": 1,
            "completion_percentage": 100.0,
            "status": "Approved",
            "submission_requirement": "IEEE-format literature review and proposal document",
            "submission_status": "Approved",
            "faculty_feedback": "Excellent rigor in mathematical comparison of self-attention mechanisms. Approved.",
            "faculty_score": 92.0,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "ms-02",
            "project_id": "PRJ-2026-001",
            "title": "Milestone 2: Requirement Analysis & Dataset Preparation",
            "description": "DICOM preprocessing pipeline, normalization, data augmentation, and federated client simulation harness setup.",
            "start_date": "2026-02-01",
            "due_date": "2026-02-20",
            "order_index": 2,
            "completion_percentage": 100.0,
            "status": "Approved",
            "submission_requirement": "SRS Document and data ingestion validation notebook",
            "submission_status": "Approved",
            "faculty_feedback": "Preprocessing steps well verified. Check for class imbalance in benign vs malignant slices.",
            "faculty_score": 88.0,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "ms-03",
            "project_id": "PRJ-2026-001",
            "title": "Milestone 3: System Design & Federated Architecture",
            "description": "Design of FedAvg/FedProx server aggregator, differential privacy clipping, and microservices API contracts.",
            "start_date": "2026-02-22",
            "due_date": "2026-03-15",
            "order_index": 3,
            "completion_percentage": 85.0,
            "status": "In Progress",
            "submission_requirement": "System Architecture Design Document & Sequence Diagrams",
            "submission_status": "Submitted",
            "faculty_feedback": "Architecture is well structured. Ensure client dropouts are handled gracefully.",
            "faculty_score": 85.0,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "ms-04",
            "project_id": "PRJ-2026-001",
            "title": "Milestone 4: Core Implementation & Model Training",
            "description": "Training Vision Transformers over PyTorch Flower federated learning framework with WandB telemetry.",
            "start_date": "2026-03-16",
            "due_date": "2026-04-10",
            "order_index": 4,
            "completion_percentage": 40.0,
            "status": "In Progress",
            "submission_requirement": "Source code repository checkpoint & training loss convergence curves",
            "submission_status": "Pending",
            "faculty_feedback": None,
            "faculty_score": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "ms-05",
            "project_id": "PRJ-2026-001",
            "title": "Milestone 5: Validation, Testing & Security Audit",
            "description": "Differential privacy leakage evaluation and multi-metric ROC-AUC verification.",
            "start_date": "2026-04-11",
            "due_date": "2026-04-30",
            "order_index": 5,
            "completion_percentage": 0.0,
            "status": "Not Started",
            "submission_requirement": "Comprehensive test audit report",
            "submission_status": "Pending",
            "faculty_feedback": None,
            "faculty_score": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "ms-06",
            "project_id": "PRJ-2026-001",
            "title": "Milestone 6: Final Presentation & Capstone Thesis",
            "description": "Final project presentation to evaluation committee and published technical thesis.",
            "start_date": "2026-05-01",
            "due_date": "2026-05-15",
            "order_index": 6,
            "completion_percentage": 0.0,
            "status": "Not Started",
            "submission_requirement": "Final thesis report & demo recording",
            "submission_status": "Pending",
            "faculty_feedback": None,
            "faculty_score": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    ]

    # Milestones for PRJ-2026-003 (At-risk demonstration project)
    milestones_p3 = [
        {
            "_id": "ms-07",
            "project_id": "PRJ-2026-003",
            "title": "Milestone 1: Swarm Communication Protocols",
            "description": "Design of peer-to-peer ROS2 micro-DDS mesh network.",
            "start_date": "2026-01-20",
            "due_date": "2026-02-10",
            "order_index": 1,
            "completion_percentage": 50.0,
            "status": "Delayed",
            "submission_requirement": "Communication protocol specification",
            "submission_status": "Pending",
            "faculty_feedback": "Submissions are overdue by 14 days. Urgent attention required.",
            "faculty_score": 45.0,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "ms-08",
            "project_id": "PRJ-2026-003",
            "title": "Milestone 2: Edge SLAM Integration",
            "description": "Implementation of visual odometry on Jetson Nano.",
            "start_date": "2026-02-12",
            "due_date": "2026-03-05",
            "order_index": 2,
            "completion_percentage": 10.0,
            "status": "Delayed",
            "submission_requirement": "Benchmarking report",
            "submission_status": "Pending",
            "faculty_feedback": "No progress reported in the last 2 weeks.",
            "faculty_score": 30.0,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    ]
    await db.milestones.insert_many(milestones_p1 + milestones_p3)

    # 5. Tasks for PRJ-2026-001
    tasks_data = [
        {
            "_id": "task-01",
            "project_id": "PRJ-2026-001",
            "milestone_id": "ms-01",
            "title": "Draft INbreast Dataset Survey & Literature Matrix",
            "description": "Tabulate sensitivity, specificity, and backbone parameters of existing papers.",
            "assigned_student_id": "usr-stud-03",
            "assigned_student_name": "Rohan Gupta",
            "priority": "HIGH",
            "due_date": "2026-01-25",
            "status": "COMPLETED",
            "completion_date": "2026-01-24T18:00:00Z",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "task-02",
            "project_id": "PRJ-2026-001",
            "milestone_id": "ms-02",
            "title": "Implement DICOM Clahe & Image Rescaling Pipeline",
            "description": "Apply contrast limited adaptive histogram equalization to enhance micro-calcifications.",
            "assigned_student_id": "usr-stud-02",
            "assigned_student_name": "Diya Sen",
            "priority": "HIGH",
            "due_date": "2026-02-15",
            "status": "COMPLETED",
            "completion_date": "2026-02-14T14:30:00Z",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "task-03",
            "project_id": "PRJ-2026-001",
            "milestone_id": "ms-03",
            "title": "Develop Flower Federated Client Strategy Module",
            "description": "Construct custom NumPyClient with differential privacy noise addition.",
            "assigned_student_id": "usr-stud-01",
            "assigned_student_name": "Aarav Patel",
            "priority": "CRITICAL",
            "due_date": "2026-03-10",
            "status": "COMPLETED",
            "completion_date": "2026-03-09T17:15:00Z",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "task-04",
            "project_id": "PRJ-2026-001",
            "milestone_id": "ms-03",
            "title": "Containerize Federated Aggregator in Docker Compose",
            "description": "Build lightweight reproducible container deployment for simulation nodes.",
            "assigned_student_id": "usr-stud-01",
            "assigned_student_name": "Aarav Patel",
            "priority": "MEDIUM",
            "due_date": "2026-03-12",
            "status": "COMPLETED",
            "completion_date": "2026-03-11T20:00:00Z",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "task-05",
            "project_id": "PRJ-2026-001",
            "milestone_id": "ms-04",
            "title": "Integrate Swin-Transformer Feature Extractor",
            "description": "Implement shifted-window multi-head attention module in PyTorch.",
            "assigned_student_id": "usr-stud-02",
            "assigned_student_name": "Diya Sen",
            "priority": "CRITICAL",
            "due_date": "2026-03-25",
            "status": "IN_PROGRESS",
            "completion_date": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "task-06",
            "project_id": "PRJ-2026-001",
            "milestone_id": "ms-04",
            "title": "Configure WandB Model Checkpoint Telemetry",
            "description": "Track learning rate schedules, client drift, and loss convergence.",
            "assigned_student_id": "usr-stud-01",
            "assigned_student_name": "Aarav Patel",
            "priority": "MEDIUM",
            "due_date": "2026-03-28",
            "status": "IN_PROGRESS",
            "completion_date": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "task-07",
            "project_id": "PRJ-2026-001",
            "milestone_id": "ms-04",
            "title": "Prepare Clinical Evaluation Metric Scripts (AUC-ROC & F1)",
            "description": "Implement multi-threshold evaluation suite.",
            "assigned_student_id": "usr-stud-03",
            "assigned_student_name": "Rohan Gupta",
            "priority": "HIGH",
            "due_date": "2026-04-05",
            "status": "TODO",
            "completion_date": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    ]

    # Tasks for PRJ-2026-003 (Demonstrating overdue tasks)
    tasks_p3 = [
        {
            "_id": "task-08",
            "project_id": "PRJ-2026-003",
            "milestone_id": "ms-07",
            "title": "Setup ROS2 Galactic on Jetson Nano",
            "description": "Flash OS and resolve CUDA library dependency conflicts.",
            "assigned_student_id": "usr-stud-06",
            "assigned_student_name": "Neha Reddy",
            "priority": "CRITICAL",
            "due_date": "2026-02-05",
            "status": "OVERDUE",
            "completion_date": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "task-09",
            "project_id": "PRJ-2026-003",
            "milestone_id": "ms-07",
            "title": "Calibrate Intel RealSense D435i Camera Sensor",
            "description": "Compute intrinsic and extrinsic camera matrix.",
            "assigned_student_id": "usr-stud-06",
            "assigned_student_name": "Neha Reddy",
            "priority": "HIGH",
            "due_date": "2026-02-08",
            "status": "OVERDUE",
            "completion_date": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    ]
    await db.tasks.insert_many(tasks_data + tasks_p3)

    # 6. Submissions
    submissions_data = [
        {
            "_id": "sub-01",
            "project_id": "PRJ-2026-001",
            "milestone_id": "ms-01",
            "version": 1,
            "title": "Milestone 1 Project Proposal & Literature Matrix",
            "notes": "Includes comparative study across 18 peer-reviewed IEEE papers.",
            "file_name": "PRJ-2026-001_Milestone_1_Proposal.pdf",
            "file_size_bytes": 1024 * 1024 * 2, # 2MB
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
            "faculty_reviewed_by": "usr-guide-01",
            "faculty_reviewed_at": "2026-01-30T11:00:00Z",
            "marks_awarded": 92.0,
            "created_at": datetime.now(timezone.utc).isoformat()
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
            "faculty_reviewed_by": "usr-guide-01",
            "faculty_reviewed_at": "2026-02-20T14:30:00Z",
            "marks_awarded": 88.0,
            "created_at": datetime.now(timezone.utc).isoformat()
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
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    ]
    await db.submissions.insert_many(submissions_data)

    # 7. Reviews
    reviews_data = [
        {
            "_id": "rev-01",
            "project_id": "PRJ-2026-001",
            "review_type": "Review 1",
            "title": "Phase 1 - Problem Definition & Concept Defense",
            "scheduled_date": "2026-02-05T14:00:00Z",
            "venue": "CSE Smart Seminar Hall 101",
            "panel_members": ["Dr. Rajesh Verma", "Dr. K. Sharma", "Dr. Priya Nair"],
            "evaluation_criteria": [
                "Clarity of Problem Statement",
                "Literature Review Depth",
                "Feasibility of Proposed Solution",
                "Presentation & Q&A Response"
            ],
            "status": "Completed",
            "max_marks": 100.0,
            "overall_marks": 89.0,
            "overall_feedback": "Strong theoretical foundation. The committee appreciates the focus on privacy preservation.",
            "student_evaluations": [
                {
                    "student_id": "usr-stud-01",
                    "student_name": "Aarav Patel",
                    "attendance": True,
                    "marks": 92.0,
                    "individual_feedback": "Excellent presentation of the federated optimization framework.",
                    "contribution_rating": "EXCELLENT"
                },
                {
                    "student_id": "usr-stud-02",
                    "student_name": "Diya Sen",
                    "attendance": True,
                    "marks": 88.0,
                    "individual_feedback": "Clear explanation of image normalization and ViT patch embeddings.",
                    "contribution_rating": "GOOD"
                },
                {
                    "student_id": "usr-stud-03",
                    "student_name": "Rohan Gupta",
                    "attendance": True,
                    "marks": 87.0,
                    "individual_feedback": "Thorough handling of the baseline dataset comparisons.",
                    "contribution_rating": "GOOD"
                }
            ],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "_id": "rev-02",
            "project_id": "PRJ-2026-001",
            "review_type": "Review 2",
            "title": "Phase 2 - Architecture Design & Mid-term Progress",
            "scheduled_date": "2026-03-20T10:30:00Z",
            "venue": "CSE Project Lab 3 & Online Evaluation",
            "panel_members": ["Dr. Rajesh Verma", "Dr. K. Sharma"],
            "evaluation_criteria": [
                "Architecture Rigor & Modular Design",
                "Prototype Demonstration",
                "Task Distribution & Team Coordination",
                "Code Quality & Repository Hygiene"
            ],
            "status": "Scheduled",
            "max_marks": 100.0,
            "overall_marks": None,
            "overall_feedback": None,
            "student_evaluations": [],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    ]
    await db.reviews.insert_many(reviews_data)

    # 8. Git Activity Seed (Simulated telemetry + ready for live API sync)
    git_activity_p1 = {
        "_id": "git-01",
        "project_id": "PRJ-2026-001",
        "connected": True,
        "repo_url": "https://github.com/torvalds/linux",
        "owner": "torvalds",
        "repo": "linux",
        "commit_count": 42,
        "pull_requests_count": 8,
        "open_issues_count": 3,
        "days_since_last_commit": 1,
        "contributors": {
            "usr-stud-01": {"commits": 22, "prs": 5, "issues": 2, "last_commit_days_ago": 1},
            "usr-stud-02": {"commits": 16, "prs": 3, "issues": 1, "last_commit_days_ago": 2},
            "usr-stud-03": {"commits": 4, "prs": 0, "issues": 0, "last_commit_days_ago": 6}
        },
        "recent_commits": [
            {"sha": "8f3a1b2", "message": "feat: implement flower differential privacy clipping hook", "author": "aarav-patel", "date": "2026-03-11T14:30:00Z"},
            {"sha": "c2b4d9e", "message": "feat: add swin transformer patch partitioning step", "author": "diya-sen", "date": "2026-03-10T18:22:00Z"},
            {"sha": "4a5c9f1", "message": "docs: update dataset preprocessing instructions", "author": "rohan-gupta", "date": "2026-03-08T11:15:00Z"}
        ],
        "last_synced_at": datetime.now(timezone.utc).isoformat()
    }
    
    git_activity_p3 = {
        "_id": "git-03",
        "project_id": "PRJ-2026-003",
        "connected": True,
        "repo_url": "https://github.com/facebook/react",
        "owner": "facebook",
        "repo": "react",
        "commit_count": 3,
        "pull_requests_count": 0,
        "open_issues_count": 5,
        "days_since_last_commit": 18,
        "contributors": {
            "usr-stud-06": {"commits": 3, "prs": 0, "issues": 1, "last_commit_days_ago": 18},
            "usr-stud-02": {"commits": 0, "prs": 0, "issues": 0, "last_commit_days_ago": 99}
        },
        "recent_commits": [
            {"sha": "1a2b3c4", "message": "initial commit of drone control script", "author": "neha-reddy", "date": "2026-02-22T09:00:00Z"}
        ],
        "last_synced_at": datetime.now(timezone.utc).isoformat()
    }
    await db.git_activity.insert_many([git_activity_p1, git_activity_p3])

    # 9. Compute Real AI Health Scores and Seed into health_scores collection
    p1_health = health_engine.calculate_health(
        project_id="PRJ-2026-001",
        milestones=milestones_p1,
        tasks=tasks_data,
        submissions=submissions_data,
        reviews=reviews_data,
        git_data=git_activity_p1,
        feedbacks=[{"score": 90.0, "comment": "Good consistent work"}]
    )
    await db.health_scores.insert_one(p1_health.model_dump())

    p3_health = health_engine.calculate_health(
        project_id="PRJ-2026-003",
        milestones=milestones_p3,
        tasks=tasks_p3,
        submissions=[],
        reviews=[],
        git_data=git_activity_p3,
        feedbacks=[{"score": 40.0, "comment": "Delayed deliverables"}]
    )
    await db.health_scores.insert_one(p3_health.model_dump())

    # 10. Notifications
    notifications_data = [
        {
            "_id": "notif-01",
            "recipient_id": "usr-stud-01",
            "title": "Review 2 Scheduled",
            "message": "Phase 2 Mid-term review has been scheduled for March 20, 2026 in CSE Project Lab 3.",
            "notification_type": "Review Scheduled",
            "project_id": "PRJ-2026-001",
            "link": "/projects/PRJ-2026-001?tab=reviews",
            "is_read": False,
            "created_at": (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat()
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
            "created_at": (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
        },
        {
            "_id": "notif-03",
            "recipient_id": "usr-coord-01",
            "title": "At-Risk Project Alert",
            "message": "PRJ-2026-003 (Drone Swarm Navigation) health dropped to 41/100 due to overdue milestones and inactive repository.",
            "notification_type": "Project Became At Risk",
            "project_id": "PRJ-2026-003",
            "link": "/projects/PRJ-2026-003?tab=health",
            "is_read": False,
            "created_at": (datetime.now(timezone.utc) - timedelta(hours=5)).isoformat()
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
            "created_at": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        }
    ]
    await db.notifications.insert_many(notifications_data)

    logger.info("MongoDB seed successfully completed with complete realistic department project data!")

if __name__ == "__main__":
    import asyncio
    from app.db.mongodb import connect_to_mongo, close_mongo_connection
    async def run():
        await connect_to_mongo()
        await seed_database(force_refresh=True)
        await close_mongo_connection()
    asyncio.run(run())
