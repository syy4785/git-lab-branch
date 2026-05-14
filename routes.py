from . import db
from flask import Flask,Blueprint, render_template, request, redirect, url_for, flash,session
from . import model  
from . import utils
from sqlalchemy import text

bp = Blueprint('main', __name__)

@bp.route('/') #将此函数绑定到根路径
@utils.login_required()
def index():
    # 已登录
    if 'user_id' in session:
        return render_template('index.html')
    # 没登录就跳转登录页
    return redirect(url_for('main.login'))


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')

        user = model.User.query.filter_by(username=username, role=role).first()
        if user and user.password == password:
            session['user_id'] = user.id
            session['role'] = user.role
            flash('登录成功')
            return redirect(url_for('main.dashboard'))
        else:
            flash('用户名、密码或身份错误')
    return render_template('login.html')

@bp.route('/dashboard')
@utils.login_required()
def dashboard():
    role = session.get('role')
    return render_template('dashboard.html', role=role)

#管理员功能
#添加用户
@bp.route('/add_user', methods=['GET', 'POST'])
@utils.login_required(role='admin')
def add_user():
    if request.method == 'POST':
        role = request.form['role']
        username = request.form['username']
        password = request.form['password']

        if not role or not username or not password:
            flash('请填写完整信息')
            return redirect(url_for('main.add_user'))

        existing = model.User.query.filter_by(username=username).first()
        if existing:
            flash('用户名已存在')
            return redirect(url_for('main.add_user'))

        #新建用户
        new_user = model.User(username=username, password=password, role=role)
        db.session.add(new_user)
        db.session.commit()
        flash(f'{role} 添加成功')
        return redirect(url_for('main.dashboard'))
    
    return render_template('add_user.html')

#删除用户
@bp.route('/delete_user', methods=['GET', 'POST'])
@utils.login_required(role='admin')
def delete_user():
    if request.method == 'POST':
        user_id = request.form['user_id']
        user = model.User.query.get(user_id)
        if user:
            if user.role == 'admin':
                admin_count = model.User.query.filter_by(role='admin').count()
                if admin_count <= 1:
                    flash('系统中至少需要一个管理员，无法删除该管理员用户。')
                    return redirect(url_for('main.delete_user', role=user.role))
            # 通过判断后执行删除
            db.session.delete(user)
            db.session.commit()
            flash('用户已删除')
            return redirect(url_for('main.dashboard'))
        else:
            flash('用户不存在')
            return redirect(url_for('main.delete_user'))
    
    selected_role = request.args.get('role')
    users = model.User.query.filter_by(role=selected_role).all() if selected_role else []
    return render_template('delete_user.html', users=users, selected_role=selected_role)


@bp.route('/logout')
def logout():
    session.clear()
    flash('已退出登录')
    return redirect(url_for('main.login'))

#医生功能
# 删除医生
@bp.route('/delete_doctor', methods=['GET', 'POST'])
@utils.login_required(role='doctor')  
def delete_doctor():
    if request.method == 'POST':
        doctor_id = request.form.get('doctor_id')

        if not doctor_id:
            flash("未选择医生")
            return redirect(url_for('main.delete_doctor'))

        try:
            doctor_id_int = int(doctor_id)
        except ValueError:
            flash("无效的医生ID")
            return redirect(url_for('main.delete_doctor'))

        doctor = model.doctor.query.get(doctor_id_int)
        if doctor:
            try:
                # 删除医生（级联删除相关病例）
                db.session.delete(doctor)
                db.session.commit()

                flash("医生及相关病例已删除")
                return redirect(url_for('main.dashboard'))
            except Exception as e:
                db.session.rollback()
                flash("删除医生失败：" + str(e))
        else:
            flash("医生不存在")
        return redirect(url_for('main.delete_doctor'))

    # GET请求展示医生列表供选择删除
    doctors = model.doctor.query.all()
    return render_template('delete_doctor.html', doctors=doctors)


# 删除宠物（级联删除病例Case，依赖数据库外键约束）
@bp.route('/delete_pet', methods=['GET', 'POST'])
@utils.login_required(role='doctor')
def delete_pet():
    if request.method == 'POST':
        pet_id = request.form.get('pet_id')
        if not pet_id:
            flash("未选择宠物")
            return redirect(url_for('main.delete_pet'))
        
        try:
            pet_id_int = int(pet_id)
        except ValueError:
            flash("无效的宠物ID")
            return redirect(url_for('main.delete_pet'))

        pet = model.pet.query.get(pet_id_int)
        if not pet:
            flash("宠物不存在")
            return redirect(url_for('main.delete_pet'))

        try:
            db.session.delete(pet)
            db.session.commit()
            flash("宠物及相关病例已删除")
            return redirect(url_for('main.dashboard'))
        except Exception as e:
            db.session.rollback()
            flash("删除宠物失败：" + str(e))

        return redirect(url_for('main.delete_pet'))

    pets = model.pet.query.all()
    return render_template('delete_pet.html', pets=pets)

#添加主人
@bp.route('/add_owner', methods=['GET', 'POST'])
@utils.login_required(role='doctor')
def add_owner():
    if request.method == 'POST':
        name = request.form.get('name')
        tel = request.form.get('tel')
        if name and tel:
            owner = model.pet_owner(owner_name=name, owner_tel=tel)
            db.session.add(owner)
            db.session.commit()
            flash('成功添加主人信息')
            return redirect(url_for('main.dashboard'))
        else:
            flash('请填写完整信息')
    return render_template('add_owner.html')


#添加宠物
@bp.route('/add_pet', methods=['GET', 'POST'])
@utils.login_required(role='doctor')
def add_pet():
    owners = model.pet_owner.query.all()
    if request.method == 'POST':
        name = request.form.get('name')
        owner_id = request.form.get('owner_id')
        variety = request.form.get('variety')
        if name and owner_id:
            pet = model.pet(name=name, owner_id=owner_id, variety=variety)
            db.session.add(pet)
            db.session.commit()
            flash('成功添加宠物信息')
            return redirect(url_for('main.dashboard'))
        else:
            flash('请填写完整信息')
    return render_template('add_pet.html', owners=owners)

from sqlalchemy.exc import OperationalError

#添加病例
@bp.route('/add_case', methods=['GET', 'POST'])
@utils.login_required(role='doctor')
def add_case():
    pets = model.pet.query.all()
    doctors = model.doctor.query.all()
    medicines = model.medicine.query.all()

    if request.method == 'POST':
        pet_id = request.form.get('pet_id')
        doctor_id = request.form.get('doctor_id')
        symptom = request.form.get('symptom')
        medicine_ids = request.form.getlist('medicine_ids')

        try:
            new_case = model.case(pet_id=pet_id, doctor_id=doctor_id, symptom=symptom)
            db.session.add(new_case)
            db.session.flush()  # 获取 case_id

            for mid in medicine_ids:
                treatment = model.treatment(case_id=new_case.case_id, medicine_id=mid)
                db.session.add(treatment)

            db.session.commit()
            flash('成功添加病例和治疗方案')
            return redirect(url_for('main.dashboard'))

        except OperationalError as e:
            db.session.rollback()
            # 捕捉由触发器抛出的异常信息
            if '症状描述不能超过20个字' in str(e.orig):
                flash('添加失败:症状描述不能超过20个字')
            else:
                flash('数据库操作失败：' + str(e.orig))
            return redirect(url_for('main.add_case'))

        except Exception as e:
            db.session.rollback()
            flash('发生未知错误：' + str(e))
            return redirect(url_for('main.add_case'))

    return render_template('add_case.html', pets=pets, doctors=doctors, medicines=medicines)


# 添加医生
@bp.route('/add_doctor', methods=['GET', 'POST'])
@utils.login_required(role='doctor')
def add_doctor():
    if request.method == 'POST':
        name = request.form.get('name')
        if name:
            new_doc = model.doctor(name=name)
            try:
                db.session.add(new_doc)
                db.session.commit()
                flash("医生添加成功")
                return redirect(url_for('main.dashboard'))
            except Exception as e:
                db.session.rollback()
                flash("添加失败"+str(e))
        return redirect(url_for('main.add_doctor'))
    return render_template('add_doctor.html')

# 删除主人
@bp.route('/delete_owner', methods=['GET', 'POST'])
@utils.login_required(role='doctor')
def delete_owner():
    if request.method == 'POST':
        owner_id = request.form.get('owner_id')
        owner = model.pet_owner.query.get(owner_id)
        if owner:
            if owner.pets:  # 若存在宠物则拒绝删除
                flash("该主人还有宠物，无法删除")
            else:
                try:
                    db.session.delete(owner)
                    db.session.commit()
                    flash("主人删除成功")
                    return redirect(url_for('main.dashboard'))
                except Exception:
                    db.session.rollback()
                    flash("删除失败")
        else:
            flash("主人不存在")
        return redirect(url_for('main.delete_owner'))

    owners = model.pet_owner.query.all()
    return render_template('delete_owner.html', owners=owners)

#更改病例
# 选择医生和宠物以编辑病例
@bp.route('/select_case_to_edit', methods=['GET', 'POST'])
@utils.login_required(role='doctor')
def select_case_to_edit():
    doctors = model.doctor.query.all()
    pets = model.pet.query.all()
    if request.method == 'POST':
        doctor_id = request.form.get('doctor_id')
        pet_id = request.form.get('pet_id')
        case = model.case.query.filter_by(doctor_id=doctor_id, pet_id=pet_id).order_by(model.case.case_id.desc()).first()
        if case:
            return redirect(url_for('main.edit_case', case_id=case.case_id))
        else:
            flash("未找到该医生与该宠物对应的病例")
    return render_template('select_case_to_edit.html', doctors=doctors, pets=pets)
# 显示编辑页
@bp.route('/edit_case/<int:case_id>', methods=['GET'])
@utils.login_required(role='doctor')
def edit_case(case_id):
    target_case = model.case.query.get_or_404(case_id)
    medicines = model.medicine.query.all()

    used_meds = model.treatment.query.filter_by(case_id=case_id).all()
    used_medicine_ids = [t.medicine_id for t in used_meds]

    return render_template(
        'edit_case.html',
        case=target_case,
        medicines=medicines,
        used_medicine_ids=used_medicine_ids
    )

@bp.route('/update_case/<int:case_id>', methods=['POST'])
def update_case(case_id):
    new_symptom = request.form['symptom']
    new_medicine_ids = request.form.getlist('medicine_ids')  # 获得新选择的药品ID
    new_medicine_ids_sorted = sorted([str(mid) for mid in new_medicine_ids])
    new_medicine_ids_str = ",".join(new_medicine_ids_sorted)

    try:#调用过程
        db.session.execute(text("CALL update_case_symptom(:case_id, :symptom, :med_ids)"), {
            "case_id": case_id,
            "symptom": new_symptom,
            "med_ids": new_medicine_ids_str
        })

        for mid in new_medicine_ids:
            db.session.execute(
                text("INSERT INTO treatment (case_id, medicine_id) VALUES (:case_id, :mid)"),
                {"case_id": case_id, "mid": mid}
            )

        db.session.commit()
        flash("病例及用药信息修改成功！")
        return redirect(url_for('main.dashboard'))
    except OperationalError as e:
        db.session.rollback()
        # 捕捉由触发器抛出的异常信息
        if '未发生任何更改，操作中止' in str(e.orig):
            flash('修改失败：症状和用药信息未发生变化')
        else:
            flash('数据库操作失败：' + str(e.orig))
        return redirect(url_for('main.edit_case', case_id=case_id))

    except Exception as e:
        db.session.rollback()
        flash("修改失败：" + str(e))
        return redirect(url_for('main.dashboard'))


@bp.route('/view_all_cases', methods=['GET'])
@utils.login_required(role='doctor')
def view_all_cases():
    # 获取筛选条件
    doctor_id = request.args.get('doctor_id', type=int)
    pet_id = request.args.get('pet_id', type=int)
    medicine_name = request.args.get('medicine_name', type=str)
    keyword = request.args.get('keyword', '', type=str)

    sql = "SELECT * FROM view_case_info WHERE 1=1"
    params = {}

    if doctor_id:
        sql += " AND doctor_id = :doctor_id"
        params['doctor_id'] = doctor_id
    if pet_id:
        sql += " AND pet_id = :pet_id"
        params['pet_id'] = pet_id
    if medicine_name:
        sql += " AND medicine_name LIKE :medicine_name"
        params['medicine_name'] = f"%{medicine_name}%"
    if keyword:
        sql += " AND symptom LIKE :keyword"
        params['keyword'] = f"%{keyword}%"

    try:
        result = db.session.execute(text(sql), params).fetchall()
        cases = [dict(row._mapping) for row in result]

        # 仍然使用 ORM 获取下拉框选项
        doctors = model.doctor.query.all()
        pets = model.pet.query.all()
        medicines = model.medicine.query.all()

        return render_template('view_all_cases.html',
                               cases=cases,
                               doctors=doctors,
                               pets=pets,
                               medicines=medicines,
                               selected_doctor_id=doctor_id,
                               selected_pet_id=pet_id,
                               selected_medicine_name=medicine_name,
                               keyword=keyword)

    except Exception as e:
        flash("查询失败：" + str(e))
        return render_template('view_all_cases.html',
                               cases=[],
                               doctors=[],
                               pets=[],
                               medicines=[],
                               selected_doctor_id=doctor_id,
                               selected_pet_id=pet_id,
                               selected_medicine_name=medicine_name,
                               keyword=keyword)



#药品师

# 添加药品
@bp.route('/add_medicine', methods=['GET', 'POST'])
@utils.login_required(role='pharmacist')
def add_medicine():
    if request.method == 'POST':
        name = request.form.get('name')
        stock = request.form.get('stock')
        indications = request.form.get('indications')  # 新增

        if name and stock.isdigit():
            medicine = model.medicine(
                name=name,
                stock=int(stock),
                indications=indications
            )
            db.session.add(medicine)
            db.session.commit()
            flash('成功添加药品')
            return redirect(url_for('main.dashboard'))
        else:
            flash('请填写完整且合法的信息')
    return render_template('add_medicine.html')

#修改药品库存
@bp.route('/edit_medicine', methods=['GET', 'POST'])
@utils.login_required(role='pharmacist')
def edit_medicine():
    medicines = model.medicine.query.all()

    if request.method == 'POST':
        medicine_id = request.form.get('medicine_id')
        new_stock = request.form.get('stock')

        if not medicine_id or not new_stock or not new_stock.isdigit():
            print("POST data:", request.form)
            print("medicine_id:", medicine_id)
            print("stock:", new_stock)

            flash('请输入合法信息')
            return render_template('edit_medicine.html', medicines=medicines)

        medicine = model.medicine.query.get(medicine_id)
        if medicine:
            medicine.stock = int(new_stock)
            db.session.commit()
            flash('库存修改成功')
        else:
            flash('未找到对应药品')

        return redirect(url_for('main.edit_medicine'))

    return render_template('edit_medicine.html', medicines=medicines)



# 查看所有药品
@bp.route('/view_medicines')
@utils.login_required(role='pharmacist')
def view_medicines():
    medicines = model.medicine.query.all()
    return render_template('view_medicines.html', medicines=medicines)

# 单独删除药品页面
@bp.route('/delete_medicine', methods=['GET', 'POST'])
@utils.login_required(role='pharmacist')
def delete_medicine():
    medicines = model.medicine.query.all()

    if request.method == 'POST':
        medicine_id = request.form.get('medicine_id')
        if not medicine_id:
            flash("请选择要删除的药品")
            return render_template('delete_medicine.html', medicines=medicines)

        medicine = model.medicine.query.get(medicine_id)
        if medicine:
            db.session.delete(medicine)
            db.session.commit()
            flash(f"成功删除药品：{medicine.name}")
        else:
            flash("未找到该药品")

        return redirect(url_for('main.delete_medicine'))

    return render_template('delete_medicine.html', medicines=medicines)


# 从药品列表中删除药品
@bp.route('/delete_medicine/<int:medicine_id>', methods=['POST'])
@utils.login_required(role='pharmacist')
def delete_medicine_by_id(medicine_id):
    medicine = model.medicine.query.get_or_404(medicine_id)
    db.session.delete(medicine)
    db.session.commit()
    flash(f"已删除药品：{medicine.name}")
    return redirect(url_for('main.view_medicines'))

