from functools import wraps
from flask import session, redirect, url_for, flash

def login_required(role=None):
    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(*args, **kwargs):
            if 'user_id' not in session:
                flash('请先登录')
                return redirect(url_for('main.login'))
            if role and session.get('role') != role:
                flash('无权限访问')
                return redirect(url_for('main.index'))
            return view_func(*args, **kwargs)
        return wrapped_view
    return decorator
