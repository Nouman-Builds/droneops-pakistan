"""Demo seed."""
from app.db.session import Base, SessionLocal, engine, ensure_added_columns
from app import models
from app.models.core import Drone, DroneStatus, Role, User
from app.schemas.auth import UserCreate
from app.services.auth_service import create_user

DEMO_USERS = [
    ("System Administrator", "admin@droneops.pk", "Admin@123", Role.ADMIN),
    ("Mission Planner", "planner@droneops.pk", "Planner@123", Role.PLANNER),
    ("Drone Operator", "operator@droneops.pk", "Operator@123", Role.OPERATOR),
]

def seed() -> None:
    Base.metadata.create_all(bind=engine)
    ensure_added_columns()
    db = SessionLocal()
    try:
        for name, email, password, role in DEMO_USERS:
            if not db.query(User).filter(User.email == email).first():
                create_user(db, UserCreate(name=name, email=email, password=password, role=role))
                print(f"created {email} ({role.value})")
            else:
                print(f"exists  {email}")
        demo_drones = [
            ("D-001", "Surveyor One", "Surveyor X2", 90, 95, 40, 2, DroneStatus.AVAILABLE),
            ("D-002", "Rescue Lifeline", "HeavyLift H8", 25, 88, 35, 8, DroneStatus.AVAILABLE),
            ("D-003", "Glacier Watcher", "LongRange L70", 85, 92, 70, 3, DroneStatus.MAINTENANCE),
            ("D-004", "Crop Scout", "AgriScan A4", 76, 90, 45, 4, DroneStatus.AVAILABLE),
        ]
        for code, name, model, batt, health, mins, payload, status_ in demo_drones:
            if not db.query(Drone).filter(Drone.code == code).first():
                db.add(Drone(code=code, name=name, model=model, battery_percent=batt,
                             battery_health=health, max_flight_minutes=mins,
                             payload_capacity_kg=payload, status=status_))
                print(f"created drone {code} {name}")
        db.commit()
        from app.services.quality_service import seed_quality
        print("quality seed:", seed_quality(db))
    finally:
        db.close()

if __name__ == "__main__":
    seed()
