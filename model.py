from . import db

class User(db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(255), nullable=False, unique=True)
    password = db.Column(db.String(255), nullable=False)  
    role = db.Column(db.String(20), nullable=False)  # 'doctor', 'pharmacist', 'admin'

class medicine(db.Model):
    __tablename__ = 'medicine'
    medicine_id = db.Column(db.Integer, primary_key=True,autoincrement=True)
    name = db.Column(db.String(100))
    indications = db.Column(db.String(100))
    stock = db.Column(db.Integer,nullable=False)

    treatments = db.relationship('treatment', backref='medicine', lazy=True,cascade='all, delete-orphan')

class pet_owner(db.Model):
    __tablename__ = 'pet_owner'
    owner_id = db.Column(db.Integer, primary_key=True,autoincrement=True)
    owner_name = db.Column(db.String(100))
    owner_tel = db.Column(db.String(11),nullable=False)

    pets = db.relationship('pet', backref='owner', lazy=True)

class pet (db.Model):
    __tablename__ = 'pet'
    pet_id = db.Column(db.Integer, primary_key=True,autoincrement=True)
    name = db.Column(db.String(100))
    owner_id = db.Column(db.Integer,db.ForeignKey('pet_owner.owner_id'))
    variety = db.Column(db.String(50))

    cases = db.relationship('case', backref='pet', lazy=True,cascade='all, delete-orphan')

class doctor (db.Model):
    __tablename__ = 'doctor'
    doctor_id = db.Column(db.Integer, primary_key=True,autoincrement=True)
    name = db.Column(db.String(100))

    cases = db.relationship('case', backref='doctor', lazy=True,cascade='all, delete-orphan')
   
class case (db.Model):
    __tablename__ = 'case'
    case_id = db.Column(db.Integer, primary_key=True,autoincrement=True)
    pet_id = db.Column(db.Integer,db.ForeignKey('pet.pet_id', ondelete='CASCADE'))
    doctor_id = db.Column(db.Integer,db.ForeignKey('doctor.doctor_id', ondelete='CASCADE'))
    symptom = db.Column(db.String(100))

    treatments = db.relationship('treatment', backref='case', lazy=True,cascade='all, delete-orphan')

class treatment (db.Model):
    __tablename__ = 'treatment'
    case_id = db.Column(db.Integer, db.ForeignKey('case.case_id', ondelete='CASCADE'))
    medicine_id = db.Column(db.Integer,db.ForeignKey('medicine.medicine_id', ondelete='CASCADE'))
    __table_args__ = (
        db.PrimaryKeyConstraint('case_id', 'medicine_id'),
    )

   
