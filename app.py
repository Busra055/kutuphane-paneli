from flask import Flask, render_template, request, redirect, url_for, session, g
from datetime import timedelta
import pyodbc
from werkzeug.security import generate_password_hash, check_password_hash  # Şifre hashleme için

app = Flask(__name__)
app.secret_key = 'gizli_anahtar123'
app.permanent_session_lifetime = timedelta(minutes=15)

ADMIN_EMAIL = 'admin@example.com'  # Admin e-posta sabiti

def get_db_connection():
    server = 'BUSRA\\SQLEXPRESS'
    database = 'KutuphaneDB'
    connection_string = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};Trusted_Connection=yes;'
    return pyodbc.connect(connection_string)

@app.before_request
def before_request():
    g.db = get_db_connection()

@app.after_request
def after_request(response):
    g.db.close()
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

@app.route('/')
def giris_sayfasi():
    session.clear()
    return render_template("index.html")

@app.route('/giris', methods=['POST'])
def giris_yap():
    email = request.form.get('email', '').strip()
    sifre = request.form.get('sifre', '').strip()

    if not email or not sifre:
        return "E-posta ve şifre boş bırakılamaz!"

    cursor = g.db.cursor()
    cursor.execute("SELECT * FROM kullanicilar WHERE email = ?", (email,))
    kullanici = cursor.fetchone()

    if kullanici:
        veritabanindaki_hashli_sifre = kullanici[3]  # doğru indexi buraya koy
        if check_password_hash(veritabanindaki_hashli_sifre, sifre):
            session.permanent = True
            session['kullanici_email'] = email
            return redirect(url_for("panel"))
        else:
            return "Şifre yanlış!"
    else:
        return "Kullanıcı bulunamadı!"



@app.route('/uye-ol', methods=['GET', 'POST'])
def uye_ol():
    if request.method == 'POST':
        ad_soyad = request.form['ad_soyad'].strip()
        email = request.form['email'].strip()
        sifre = request.form['sifre']
        sifre_tekrar = request.form['sifre_tekrar']
        telefon = request.form['telefon']
        dogum_tarihi = request.form['dogum_tarihi']

        if sifre != sifre_tekrar:
            return render_template("uye-ol.html", hata="Şifreler uyuşmuyor!")

        cursor = g.db.cursor()
        cursor.execute("SELECT id FROM kullanicilar WHERE email = ?", (email,))
        var_mi = cursor.fetchone()
        if var_mi:
            return render_template("uye-ol.html", hata="Bu e-posta zaten kayıtlı!")

        hashli_sifre = generate_password_hash(sifre)
        cursor.execute("""
            INSERT INTO kullanicilar (ad_soyad, email, sifre, telefon, dogum_tarihi)
            VALUES (?, ?, ?, ?, ?)
        """, (ad_soyad, email, hashli_sifre, telefon, dogum_tarihi))
        g.db.commit()

        return redirect(url_for('giris_sayfasi'))

    return render_template("uye-ol.html")


@app.route('/panel')
def panel():
    if 'kullanici_email' not in session:
        return redirect(url_for('giris_sayfasi'))

    email = session['kullanici_email']
    cursor = g.db.cursor()
    cursor.execute("SELECT * FROM kullanicilar WHERE email = ?", (email,))
    kullanici = cursor.fetchone()
    return render_template("dashboard.html", kullanici=kullanici)

@app.route('/kullanici-guncelle/<int:id>', methods=['GET', 'POST'])
def kullanici_guncelle(id):
    if 'kullanici_email' not in session:
        return redirect(url_for('giris_sayfasi'))

    cursor = g.db.cursor()
    if request.method == 'POST':
        ad_soyad = request.form['ad_soyad']
        email = request.form['email']
        cursor.execute("""
            UPDATE kullanicilar 
            SET ad_soyad = ?, email = ?
            WHERE id = ?
        """, (ad_soyad, email, id))
        g.db.commit()
        return render_template('kullanici-guncelle.html', kullanici=(id, ad_soyad, email), success=True)

    cursor.execute("SELECT id, ad_soyad, email FROM kullanicilar WHERE id = ?", (id,))
    kullanici = cursor.fetchone()
    return render_template('kullanici-guncelle.html', kullanici=kullanici)


@app.route('/sifre-degistir/<int:kullanici_id>', methods=['GET', 'POST'])
def sifre_degistir(kullanici_id):
    if request.method == 'POST':
        yeni_sifre = request.form['yeni_sifre']
        sifre_tekrar = request.form['sifre_tekrar']

        if yeni_sifre != sifre_tekrar:
            flash('Şifreler eşleşmiyor!', 'danger')
            return redirect(request.url)

        # Şifreyi güncelle (SQL Server kullanıyorsan buna göre uyarlayabilirim)
        cursor = conn.cursor()
        sorgu = "UPDATE Kullanicilar SET sifre = ? WHERE id = ?"
        cursor.execute(sorgu, (yeni_sifre, kullanici_id))
        conn.commit()
        cursor.close()

        flash('Şifreniz başarıyla güncellendi.', 'success')
        return redirect('/panel')  # veya başka bir sayfa

    return render_template('sifre-degistir.html', kullanici_id=kullanici_id)


@app.route('/kitap-listesi', methods=['GET', 'POST'])
def kitap_listesi():
    if 'kullanici_email' not in session:
        return redirect(url_for('giris_sayfasi'))

    cursor = g.db.cursor()
    if request.method == 'POST':
        arama = request.form['arama']
        cursor.execute("SELECT * FROM kitaplar WHERE kitap_adi LIKE ? OR yazar LIKE ?", ('%' + arama + '%', '%' + arama + '%'))
    else:
        cursor.execute("SELECT * FROM kitaplar")
    kitaplar = cursor.fetchall()
    return render_template('kitap-listesi.html', kitaplar=kitaplar)

@app.route('/kitap_sil/<int:kitap_id>', methods=['GET', 'POST'])
def kitap_sil(kitap_id):
    if 'kullanici_email' not in session:
        return redirect(url_for('giris_sayfasi'))

    # Sadece admin erişmeli
    if session['kullanici_email'] != ADMIN_EMAIL:
        return "Bu sayfaya sadece admin erişebilir!", 403

    if request.method == 'POST':
        sifre = request.form['yonetici_sifre']
        # Admin şifresi doğrulaması
        cursor = g.db.cursor()
        cursor.execute("SELECT sifre FROM kullanicilar WHERE email = ?", (ADMIN_EMAIL,))
        admin = cursor.fetchone()

        if not admin or not check_password_hash(admin[0], sifre):
            return render_template('kitap-sil.html', kitap_id=kitap_id, error="Yetkisiz giriş! Şifre yanlış.")

        cursor.execute("DELETE FROM kitaplar WHERE id = ?", (kitap_id,))
        g.db.commit()
        return redirect(url_for('kitap_listesi'))

    return render_template('kitap-sil.html', kitap_id=kitap_id)

@app.route('/uyeler')
def uyeler():
    if 'kullanici_email' not in session:
        return redirect(url_for('giris_sayfasi'))

    if session['kullanici_email'] != ADMIN_EMAIL:
        return "Bu sayfaya sadece admin erişebilir!", 403

    cursor = g.db.cursor()
    cursor.execute("SELECT id, ad_soyad, email, telefon, dogum_tarihi FROM kullanicilar")
    uyeler = cursor.fetchall()
    return render_template("uyeler.html", uyeler=uyeler)

@app.route('/uye-duzenle/<int:id>', methods=['GET', 'POST'])
def uye_duzenle(id):
    if not session.get("admin"):  # sadece admin erişsin
        return redirect(url_for("giris_sayfasi"))

    cursor = conn.cursor()
    
    if request.method == 'POST':
        ad_soyad = request.form['ad_soyad']
        email = request.form['email']
        telefon = request.form['telefon']
        dogum_tarihi = request.form['dogum_tarihi']

        query = "UPDATE Uyeler SET ad_soyad = ?, email = ?, telefon = ?, dogum_tarihi = ? WHERE id = ?"
        cursor.execute(query, (ad_soyad, email, telefon, dogum_tarihi, id))
        conn.commit()
        cursor.close()
        return redirect(url_for('uyeleri_goruntule'))

    # GET işlemi: formu doldurmak için mevcut kullanıcı bilgilerini çek
    cursor.execute("SELECT * FROM Uyeler WHERE id = ?", (id,))
    uye = cursor.fetchone()
    cursor.close()

    if not uye:
        return "Üye bulunamadı", 404

    return render_template('uye-duzenle.html', uye=uye)


@app.route("/admin/uye-islemler/<int:id>")
def uye_islemler(id):
    if session.get("rol") != "admin":
        return redirect("/giris")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM Islemler WHERE uye_id = ? ORDER BY tarih DESC", id)
    islemler = cursor.fetchall()
    return render_template("uye_islemler.html", islemler=islemler)

@app.route("/admin/uye-sil/<int:id>")
def uye_sil(id):
    if session.get("rol") != "admin":
        return redirect("/giris")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Uyeler WHERE id = ?", id)
    conn.commit()
    return redirect("/admin/uyeleri-goruntule")


@app.route('/kitap-ekle', methods=['GET', 'POST'])
def kitap_ekle():
    if 'kullanici_email' not in session:
        return redirect(url_for('giris_sayfasi'))

    # Sadece admin erişmeli
    if session['kullanici_email'] != ADMIN_EMAIL:
        return "Bu sayfaya sadece admin erişebilir!", 403

    if request.method == 'POST':
        sifre = request.form.get('yonetici_sifre')
        cursor = g.db.cursor()
        cursor.execute("SELECT sifre FROM kullanicilar WHERE email = ?", (ADMIN_EMAIL,))
        admin = cursor.fetchone()

        if not admin or not check_password_hash(admin[0], sifre):
            return render_template("kitap-ekle.html", hata="Yetkisiz giriş! Şifre yanlış.")

        kitap_adi = request.form['kitap_adi']
        yazar = request.form['yazar']
        adet = request.form['adet']
        cursor.execute("INSERT INTO kitaplar (kitap_adi, yazar, adet) VALUES (?, ?, ?)", (kitap_adi, yazar, adet))
        g.db.commit()
        return redirect(url_for('kitap_listesi'))

    return render_template("kitap-ekle.html")

@app.route('/odunc-al/<int:kitap_id>')
def odunc_al(kitap_id):
    if 'kullanici_email' not in session:
        return redirect(url_for('giris_sayfasi'))

    email = session['kullanici_email']
    cursor = g.db.cursor()
    cursor.execute("SELECT adet FROM kitaplar WHERE id = ?", (kitap_id,))
    kitap = cursor.fetchone()

    if kitap and kitap.adet > 0:
        cursor.execute("UPDATE kitaplar SET adet = adet - 1 WHERE id = ?", (kitap_id,))
        cursor.execute("INSERT INTO odunc_kayit (kullanici_email, kitap_id) VALUES (?, ?)", (email, kitap_id))
        g.db.commit()
    else:
        return "Kitap stokta yok!"

    return redirect(url_for('kitap_listesi'))

@app.route('/teslim-et/<int:kitap_id>')
def teslim_et(kitap_id):
    if 'kullanici_email' not in session:
        return redirect(url_for('giris_sayfasi'))

    email = session['kullanici_email']
    cursor = g.db.cursor()
    cursor.execute("""
        SELECT TOP 1 * FROM odunc_kayit
        WHERE kitap_id = ? AND kullanici_email = ? AND teslim_tarihi IS NULL
        ORDER BY odunc_tarihi DESC
    """, (kitap_id, email))
    kayit = cursor.fetchone()

    if kayit:
        cursor.execute("UPDATE odunc_kayit SET teslim_tarihi = GETDATE() WHERE id = ?", (kayit[0],))
        cursor.execute("UPDATE kitaplar SET adet = adet + 1 WHERE id = ?", (kitap_id,))
        g.db.commit()
    else:
        return "Teslim edecek kitap bulunamadı!"

    return redirect(url_for('kitap_listesi'))

@app.route('/cikis')
def cikis_yap():
    session.clear()
    return redirect(url_for('giris_sayfasi'))

if __name__ == '__main__':
    app.run(debug=True)
