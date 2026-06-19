from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'obs_secret_key_2024'
DB = os.path.join(os.path.dirname(__file__), 'obs.db')

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.executescript('''
        CREATE TABLE IF NOT EXISTS kullanici (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kullanici_adi TEXT UNIQUE NOT NULL,
            sifre TEXT NOT NULL,
            rol TEXT NOT NULL -- ogrenci, akademisyen, admin
        );

        CREATE TABLE IF NOT EXISTS ogrenci (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kullanici_id INTEGER NOT NULL,
            ad TEXT NOT NULL,
            soyad TEXT NOT NULL,
            numara TEXT UNIQUE NOT NULL,
            FOREIGN KEY(kullanici_id) REFERENCES kullanici(id)
        );

        CREATE TABLE IF NOT EXISTS akademisyen (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kullanici_id INTEGER NOT NULL,
            ad TEXT NOT NULL,
            soyad TEXT NOT NULL,
            unvan TEXT,
            FOREIGN KEY(kullanici_id) REFERENCES kullanici(id)
        );

        CREATE TABLE IF NOT EXISTS ders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kod TEXT UNIQUE NOT NULL,
            ad TEXT NOT NULL,
            akademisyen_id INTEGER,
            kredi INTEGER DEFAULT 3,
            FOREIGN KEY(akademisyen_id) REFERENCES akademisyen(id)
        );

        CREATE TABLE IF NOT EXISTS ogrenci_ders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ogrenci_id INTEGER NOT NULL,
            ders_id INTEGER NOT NULL,
            vize REAL,
            final REAL,
            proje REAL,
            sunum REAL,
            devamsizlik INTEGER DEFAULT 0,
            FOREIGN KEY(ogrenci_id) REFERENCES ogrenci(id),
            FOREIGN KEY(ders_id) REFERENCES ders(id),
            UNIQUE(ogrenci_id, ders_id)
        );
    ''')
    conn.commit()

    # Seed data
    c.execute("SELECT COUNT(*) FROM kullanici")
    if c.fetchone()[0] == 0:
        # Admin
        c.execute("INSERT INTO kullanici(kullanici_adi,sifre,rol) VALUES('admin','admin123','admin')")
        
        # Akademisyenler
        c.execute("INSERT INTO kullanici(kullanici_adi,sifre,rol) VALUES('ayse.kaya','hoca123','akademisyen')")
        aid1 = c.lastrowid
        c.execute("INSERT INTO akademisyen(kullanici_id,ad,soyad,unvan) VALUES(?,'Ayşe','Kaya','Prof. Dr.')", (aid1,))
        ak1 = c.lastrowid

        c.execute("INSERT INTO kullanici(kullanici_adi,sifre,rol) VALUES('mehmet.yilmaz','hoca123','akademisyen')")
        aid2 = c.lastrowid
        c.execute("INSERT INTO akademisyen(kullanici_id,ad,soyad,unvan) VALUES(?,'Mehmet','Yılmaz','Doç. Dr.')", (aid2,))
        ak2 = c.lastrowid

        # Öğrenciler
        c.execute("INSERT INTO kullanici(kullanici_adi,sifre,rol) VALUES('20180001','ogr123','ogrenci')")
        oid1 = c.lastrowid
        c.execute("INSERT INTO ogrenci(kullanici_id,ad,soyad,numara) VALUES(?,'Ali','Demir','20180001')", (oid1,))
        og1 = c.lastrowid

        c.execute("INSERT INTO kullanici(kullanici_adi,sifre,rol) VALUES('20180002','ogr123','ogrenci')")
        oid2 = c.lastrowid
        c.execute("INSERT INTO ogrenci(kullanici_id,ad,soyad,numara) VALUES(?,'Fatma','Çelik','20180002')", (oid2,))
        og2 = c.lastrowid

        c.execute("INSERT INTO kullanici(kullanici_adi,sifre,rol) VALUES('20180003','ogr123','ogrenci')")
        oid3 = c.lastrowid
        c.execute("INSERT INTO ogrenci(kullanici_id,ad,soyad,numara) VALUES(?,'Can','Arslan','20180003')", (oid3,))
        og3 = c.lastrowid

        # Dersler
        c.execute("INSERT INTO ders(kod,ad,akademisyen_id,kredi) VALUES('BIL301','Veri Yapıları',?,4)", (ak1,))
        d1 = c.lastrowid
        c.execute("INSERT INTO ders(kod,ad,akademisyen_id,kredi) VALUES('BIL302','Algoritmalar',?,3)", (ak1,))
        d2 = c.lastrowid
        c.execute("INSERT INTO ders(kod,ad,akademisyen_id,kredi) VALUES('BIL401','İleri Programlama',?,3)", (ak2,))
        d3 = c.lastrowid
        c.execute("INSERT INTO ders(kod,ad,akademisyen_id,kredi) VALUES('BIL201','Veri Tabanı',?,3)", (ak2,))
        d4 = c.lastrowid

        # Kayıtlar
        rows = [
            (og1, d1, 75, 80, 90, 85, 2),
            (og1, d2, 60, 55, 70, 65, 4),
            (og1, d3, 88, 92, 95, 90, 0),
            (og2, d1, 50, 45, 60, 55, 6),
            (og2, d3, 72, 78, 80, 75, 1),
            (og2, d4, 85, 88, 90, 92, 0),
            (og3, d2, 90, 95, 88, 92, 1),
            (og3, d3, 65, 70, 75, 68, 3),
            (og3, d4, 78, 82, 85, 80, 2),
        ]
        c.executemany(
            "INSERT INTO ogrenci_ders(ogrenci_id,ders_id,vize,final,proje,sunum,devamsizlik) VALUES(?,?,?,?,?,?,?)",
            rows
        )
        conn.commit()
    conn.close()

# ─── AUTH ───────────────────────────────────────────────────────────────────

@app.route('/', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        ku = request.form['kullanici_adi'].strip()
        si = request.form['sifre'].strip()
        conn = get_db()
        user = conn.execute(
            "SELECT * FROM kullanici WHERE kullanici_adi=? AND sifre=?", (ku, si)
        ).fetchone()
        conn.close()
        if user:
            session['user_id'] = user['id']
            session['rol'] = user['rol']
            session['kullanici_adi'] = user['kullanici_adi']
            if user['rol'] == 'ogrenci':
                return redirect(url_for('ogrenci_panel'))
            elif user['rol'] == 'akademisyen':
                return redirect(url_for('akademisyen_panel'))
            else:
                return redirect(url_for('admin_panel'))
        else:
            flash('Kullanıcı adı veya şifre hatalı!', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

def login_required(rol=None):
    def decorator(f):
        from functools import wraps
        @wraps(f)
        def wrapper(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(url_for('login'))
            if rol and session.get('rol') != rol:
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return wrapper
    return decorator

# ─── ÖĞRENCİ ────────────────────────────────────────────────────────────────

@app.route('/ogrenci')
@login_required('ogrenci')
def ogrenci_panel():
    conn = get_db()
    og = conn.execute(
        "SELECT * FROM ogrenci WHERE kullanici_id=?", (session['user_id'],)
    ).fetchone()
    dersler = conn.execute('''
        SELECT d.id, d.kod, d.ad, d.kredi,
               a.unvan, a.ad as hoca_ad, a.soyad as hoca_soyad,
               od.vize, od.final, od.proje, od.sunum, od.devamsizlik
        FROM ogrenci_ders od
        JOIN ders d ON d.id = od.ders_id
        JOIN akademisyen a ON a.id = d.akademisyen_id
        WHERE od.ogrenci_id=?
    ''', (og['id'],)).fetchall()
    conn.close()
    return render_template('ogrenci_panel.html', ogrenci=og, dersler=dersler)

# ─── AKADEMİSYEN ─────────────────────────────────────────────────────────────

@app.route('/akademisyen')
@login_required('akademisyen')
def akademisyen_panel():
    conn = get_db()
    ak = conn.execute(
        "SELECT * FROM akademisyen WHERE kullanici_id=?", (session['user_id'],)
    ).fetchone()
    dersler = conn.execute(
        "SELECT * FROM ders WHERE akademisyen_id=?", (ak['id'],)
    ).fetchall()
    conn.close()
    return render_template('akademisyen_panel.html', akademisyen=ak, dersler=dersler)

@app.route('/akademisyen/ders/<int:ders_id>')
@login_required('akademisyen')
def ders_detay(ders_id):
    conn = get_db()
    ak = conn.execute(
        "SELECT * FROM akademisyen WHERE kullanici_id=?", (session['user_id'],)
    ).fetchone()
    ders = conn.execute("SELECT * FROM ders WHERE id=? AND akademisyen_id=?", (ders_id, ak['id'])).fetchone()
    if not ders:
        conn.close()
        return redirect(url_for('akademisyen_panel'))
    ogrenciler = conn.execute('''
        SELECT o.id, o.ad, o.soyad, o.numara,
               od.id as od_id, od.vize, od.final, od.proje, od.sunum, od.devamsizlik
        FROM ogrenci_ders od
        JOIN ogrenci o ON o.id = od.ogrenci_id
        WHERE od.ders_id=?
        ORDER BY o.numara
    ''', (ders_id,)).fetchall()
    conn.close()
    return render_template('ders_detay.html', ders=ders, ogrenciler=ogrenciler, akademisyen=ak)

@app.route('/akademisyen/not-gir/<int:od_id>', methods=['POST'])
@login_required('akademisyen')
def not_gir(od_id):
    vize = request.form.get('vize') or None
    final = request.form.get('final') or None
    proje = request.form.get('proje') or None
    sunum = request.form.get('sunum') or None
    conn = get_db()
    conn.execute(
        "UPDATE ogrenci_ders SET vize=?, final=?, proje=?, sunum=? WHERE id=?",
        (vize, final, proje, sunum, od_id)
    )
    conn.commit()
    ders_id = conn.execute("SELECT ders_id FROM ogrenci_ders WHERE id=?", (od_id,)).fetchone()['ders_id']
    conn.close()
    flash('Notlar kaydedildi.', 'success')
    return redirect(url_for('ders_detay', ders_id=ders_id))

@app.route('/akademisyen/ogrenci/<int:ogrenci_id>')
@login_required('akademisyen')
def ogrenci_sayfasi(ogrenci_id):
    conn = get_db()
    og = conn.execute("SELECT * FROM ogrenci WHERE id=?", (ogrenci_id,)).fetchone()
    dersler = conn.execute('''
        SELECT d.id, d.kod, d.ad, d.kredi,
               a.unvan, a.ad as hoca_ad, a.soyad as hoca_soyad,
               od.vize, od.final, od.proje, od.sunum, od.devamsizlik
        FROM ogrenci_ders od
        JOIN ders d ON d.id = od.ders_id
        JOIN akademisyen a ON a.id = d.akademisyen_id
        WHERE od.ogrenci_id=?
    ''', (ogrenci_id,)).fetchall()
    conn.close()
    return render_template('ogrenci_sayfasi.html', ogrenci=og, dersler=dersler)

# ─── ADMİN ───────────────────────────────────────────────────────────────────

@app.route('/admin')
@login_required('admin')
def admin_panel():
    conn = get_db()
    ogrenciler = conn.execute(
        "SELECT o.*, k.kullanici_adi FROM ogrenci o JOIN kullanici k ON k.id=o.kullanici_id"
    ).fetchall()
    akademisyenler = conn.execute(
        "SELECT a.*, k.kullanici_adi FROM akademisyen a JOIN kullanici k ON k.id=a.kullanici_id"
    ).fetchall()
    dersler = conn.execute('''
        SELECT d.*, a.ad as hoca_ad, a.soyad as hoca_soyad, a.unvan
        FROM ders d LEFT JOIN akademisyen a ON a.id=d.akademisyen_id
    ''').fetchall()
    conn.close()
    return render_template('admin_panel.html', ogrenciler=ogrenciler, akademisyenler=akademisyenler, dersler=dersler)

@app.route('/admin/kullanici-ekle', methods=['POST'])
@login_required('admin')
def kullanici_ekle():
    rol = request.form['rol']
    ku = request.form['kullanici_adi'].strip()
    si = request.form['sifre'].strip()
    ad = request.form['ad'].strip()
    soyad = request.form['soyad'].strip()
    conn = get_db()
    try:
        conn.execute("INSERT INTO kullanici(kullanici_adi,sifre,rol) VALUES(?,?,?)", (ku, si, rol))
        uid = conn.execute("SELECT id FROM kullanici WHERE kullanici_adi=?", (ku,)).fetchone()['id']
        if rol == 'ogrenci':
            numara = request.form.get('numara', ku).strip()
            conn.execute("INSERT INTO ogrenci(kullanici_id,ad,soyad,numara) VALUES(?,?,?,?)", (uid, ad, soyad, numara))
        elif rol == 'akademisyen':
            unvan = request.form.get('unvan', '').strip()
            conn.execute("INSERT INTO akademisyen(kullanici_id,ad,soyad,unvan) VALUES(?,?,?,?)", (uid, ad, soyad, unvan))
        conn.commit()
        flash(f'{rol.capitalize()} başarıyla eklendi.', 'success')
    except Exception as e:
        flash(f'Hata: {str(e)}', 'error')
    conn.close()
    return redirect(url_for('admin_panel'))

@app.route('/admin/ders-ekle', methods=['POST'])
@login_required('admin')
def ders_ekle():
    kod = request.form['kod'].strip()
    ad = request.form['ad'].strip()
    ak_id = request.form['akademisyen_id']
    kredi = request.form.get('kredi', 3)
    conn = get_db()
    try:
        conn.execute("INSERT INTO ders(kod,ad,akademisyen_id,kredi) VALUES(?,?,?,?)", (kod, ad, ak_id, kredi))
        conn.commit()
        flash('Ders başarıyla eklendi.', 'success')
    except Exception as e:
        flash(f'Hata: {str(e)}', 'error')
    conn.close()
    return redirect(url_for('admin_panel'))

@app.route('/admin/ogrenci-ders-ekle', methods=['POST'])
@login_required('admin')
def ogrenci_ders_ekle():
    og_id = request.form['ogrenci_id']
    d_id = request.form['ders_id']
    conn = get_db()
    try:
        conn.execute("INSERT OR IGNORE INTO ogrenci_ders(ogrenci_id,ders_id) VALUES(?,?)", (og_id, d_id))
        conn.commit()
        flash('Öğrenci derse kaydedildi.', 'success')
    except Exception as e:
        flash(f'Hata: {str(e)}', 'error')
    conn.close()
    return redirect(url_for('admin_panel'))

@app.route('/admin/kullanici-sil/<int:uid>', methods=['POST'])
@login_required('admin')
def kullanici_sil(uid):
    conn = get_db()
    rol = conn.execute("SELECT rol FROM kullanici WHERE id=?", (uid,)).fetchone()
    if rol:
        if rol['rol'] == 'ogrenci':
            og = conn.execute("SELECT id FROM ogrenci WHERE kullanici_id=?", (uid,)).fetchone()
            if og:
                conn.execute("DELETE FROM ogrenci_ders WHERE ogrenci_id=?", (og['id'],))
                conn.execute("DELETE FROM ogrenci WHERE id=?", (og['id'],))
        elif rol['rol'] == 'akademisyen':
            conn.execute("DELETE FROM akademisyen WHERE kullanici_id=?", (uid,))
        conn.execute("DELETE FROM kullanici WHERE id=?", (uid,))
        conn.commit()
        flash('Kullanıcı silindi.', 'success')
    conn.close()
    return redirect(url_for('admin_panel'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5050)
