-- KULLANICILAR TABLOSU
CREATE TABLE kullanicilar (
    id INT PRIMARY KEY IDENTITY(1,1),
    ad_soyad NVARCHAR(100) NOT NULL,
    email NVARCHAR(100) NOT NULL UNIQUE,
    sifre NVARCHAR(255) NOT NULL,
    rol NVARCHAR(20) DEFAULT 'kullanici'
);

-- KITAPLAR TABLOSU
CREATE TABLE kitaplar (
    id INT PRIMARY KEY IDENTITY(1,1),
    kitap_adi NVARCHAR(100) NOT NULL,
    yazar NVARCHAR(100) NOT NULL,
    yayin_evi NVARCHAR(100),
    isbn NVARCHAR(50),
    adet INT DEFAULT 1
);

-- ÖDÜNÇ ALMA TABLOSU
CREATE TABLE odunc_alinanlar (
    id INT PRIMARY KEY IDENTITY(1,1),
    kullanici_id INT,
    kitap_id INT,
    alis_tarihi DATE DEFAULT GETDATE(),
    teslim_tarihi DATE,
    FOREIGN KEY (kullanici_id) REFERENCES kullanicilar(id),
    FOREIGN KEY (kitap_id) REFERENCES kitaplar(id)
);


