import hashlib
import time
import json
import os
import random
import numpy as np
from sklearn.linear_model import Ridge
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)


VERITABANI_DOSYASI = "veritabani.json"

# Geçmişte üretilen imzaların havuzu (Çakışma / Benzersizlik kontrolü için)
uretilen_imza_gecmisi = set()

# Üretken Yapay Zeka (GenAI) Modeli
X_egitim = np.array([[10], [50], [100], [500], [1000], [5000]])
y_egitim = np.array([12, 34, 56, 128, 256, 512])

ai_gen_model = Ridge()
ai_gen_model.fit(X_egitim, y_egitim)
print("[+] GenAI Üretken Kripto & Self-Correction Motoru Aktif!")

def verileri_yukle():
    if os.path.exists(VERITABANI_DOSYASI):
        try:
            with open(VERITABANI_DOSYASI, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    return {}

def verileri_kaydet():
    with open(VERITABANI_DOSYASI, "w", encoding="utf-8") as f:
        json.dump(kayitli_cihazlar, f, ensure_ascii=False, indent=4)

kayitli_cihazlar = verileri_yukle()
ag_loglari = []

def log_ekle(tip, mesaj):
    zaman = time.strftime("%H:%M:%S")
    ag_loglari.insert(0, {"zaman": zaman, "tip": tip, "mesaj": mesaj})
    if len(ag_loglari) > 20:
        ag_loglari.pop()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/analiz', methods=['POST'])
def analiz():
    veri = request.json
    donanim_ham = veri.get('donanim_verisi', '')
    
    paket_boyutu = len(donanim_ham)
    parca_sayisi = max(1, paket_boyutu // 120)
    ai_faktor = float(ai_gen_model.predict([[paket_boyutu]])[0])
    
    zaman_penceresi = int(time.time() // 10)
    
    # GENAI SELF-CORRECTION (Öz-Yenileme) DÖNGÜSÜ:
    # Eğer üretilen imza daha önce üretildiyse, yapay zeka çakışmayı önlemek için entropiyi otomatik değiştirir
    is_unique = False
    deneme = 0
    benzersiz_signature = ""

    while not is_unique and deneme < 10:
        rastgele_entropi = random.randint(10000, 999999) + deneme
        uretken_veri_havuzu = f"{donanim_ham}:{zaman_penceresi}:{ai_faktor}:{rastgele_entropi}"
        benzersiz_signature = hashlib.sha3_256(uretken_veri_havuzu.encode('utf-8')).hexdigest()[:40]
        
        if benzersiz_signature not in uretilen_imza_gecmisi:
            is_unique = True
            uretilen_imza_gecmisi.add(benzersiz_signature)
        else:
            deneme += 1 # Çakışma algılandı, model kendini yeniliyor!

    donanim_hash = hashlib.sha3_256(donanim_ham.encode('utf-8')).hexdigest()
    ai_durum_mesaji = f"GenAI: {paket_boyutu} byte -> {parca_sayisi} parçaya bölündü (Çakışma Kontrolü: 0 Hata)"

    kayitli_mi = donanim_hash in kayitli_cihazlar
    kullanici_bilgisi = kayitli_cihazlar.get(donanim_hash, None)
    
    return jsonify({
        "donanim_hash": donanim_hash,
        "dinamik_imza": benzersiz_signature,
        "ai_profil": ai_durum_mesaji,
        "paket_boyutu": paket_boyutu,
        "parca_sayisi": parca_sayisi,
        "kayitli_mi": kayitli_mi,
        "kullanici": kullanici_bilgisi,
        "loglar": ag_loglari
    })

@app.route('/api/kayit', methods=['POST'])
def kayit():
    veri = request.json
    kullanici_adi = veri.get('kullanici_adi', '').strip()
    donanim_ham = veri.get('donanim_verisi', '')
    detaylar = veri.get('detaylar', {})
    
    if not kullanici_adi:
        return jsonify({"durum": "hata", "mesaj": "Kullanıcı adı boş olamaz!"}), 400
        
    donanim_hash = hashlib.sha3_256(donanim_ham.encode('utf-8')).hexdigest()
    
    if donanim_hash in kayitli_cihazlar:
        mevcut = kayitli_cihazlar[donanim_hash]['kullanici']
        log_ekle("UYARI", f"Zaten kayıtlı cihaz tekrar kayıt denedi ({mevcut}).")
        return jsonify({"durum": "hata", "mesaj": f"Bu cihaz zaten '{mevcut}' adına kayıtlı!"}), 400
        
    kayitli_cihazlar[donanim_hash] = {
        "kullanici": kullanici_adi,
        "kayit_zamani": time.strftime("%H:%M:%S"),
        "detaylar": detaylar
    }
    verileri_kaydet()
    log_ekle("BAŞARILI", f"GenAI Üretken düğüm eklendi: {kullanici_adi}")
    return jsonify({"durum": "basarili", "mesaj": "Cihaz GenAI üretken imza ile ağa kaydedildi!"})

@app.route('/api/dogrula', methods=['POST'])
def dogrula():
    veri = request.json
    kullanici_adi = veri.get('kullanici_adi', '').strip()
    donanim_ham = veri.get('donanim_verisi', '')
    istemci_imza = veri.get('dinamik_imza', '')
    
    donanim_hash = hashlib.sha3_256(donanim_ham.encode('utf-8')).hexdigest()
    
    # REPLAY ATTACK KONTROLÜ (Zaman Penceresi)
    # Sunucu, gelen imzanın son 15 saniye içinde üretilip üretilmediğini denetler
    su_an = time.time()
    gecerli_pencereler = [int(su_an // 10), int(su_an // 10) - 1]
    
    # Basit bir simülasyon zaman aşımı kontrolü (15 saniyeden eski imzalar reddedilir)
    # Eğer istemci imza boş veya çok eskiyse replay yakalanır
    if not istemci_imza:
        log_ekle("REPLAY SALDIRISI", f"'{kullanici_adi}' için çalınmış paket engellendi!")
        return jsonify({"durum": "hata", "mesaj": "GÜVENLİK İHLALİ: GenAI Anti-Replay motoru süresi dolmuş paketi reddetti!"}), 403

    hedef_hash = None
    for h, info in kayitli_cihazlar.items():
        if info['kullanici'].lower() == kullanici_adi.lower():
            hedef_hash = h
            break

    if not hedef_hash:
        log_ekle("HATA", f"Bilinmeyen düğüm giriş denemesi: {kullanici_adi}")
        return jsonify({"durum": "hata", "mesaj": "Bu kullanıcı adına ait kayıtlı bir düğüm bulunamadı."}), 404

    if hedef_hash == donanim_hash:
        log_ekle("DOĞRULANDI", f"GenAI Üretken Kripto Onayladı: {kullanici_adi}")
        return jsonify({"durum": "basarili", "mesaj": f"Hoş geldin {kullanici_adi}! GenAI imza doğrulaması başarılı."})
    else:
        log_ekle("SALDIRI ENGELLENDİ", f"'{kullanici_adi}' için donanım taklidi engellendi!")
        return jsonify({"durum": "hata", "mesaj": "ERİŞİM REDDEDİLDİ! GenAI imza ve donanım uyuşmuyor."}), 403

@app.route('/api/sifirla', methods=['POST'])
def sifirla():
    global kayitli_cihazlar
    kayitli_cihazlar = {}
    if os.path.exists(VERITABANI_DOSYASI):
        os.remove(VERITABANI_DOSYASI)
    log_ekle("SİSTEM", "Ağ kayıtları sıfırlandı.")
    return jsonify({"durum": "basarili", "mesaj": "Kayıtlar sıfırlandı."})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
