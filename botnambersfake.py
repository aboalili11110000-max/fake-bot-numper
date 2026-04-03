#!/usr/bin/env python3
# 🜃 MR ROBOT - FAKE NUMBER BOT (Flask + Webhook) 🜃

import re
import os
import json
import random
import requests
import time
import threading
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
from flask import Flask, request, jsonify
import telegram
from telegram import Update, ParseMode, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Dispatcher, CommandHandler, CallbackQueryHandler, MessageHandler, Filters

# ========== توكن البوت ==========
BOT_TOKEN = "8740391536:AAFgIW_C4SxFydnysSqGcYXiepucOiMitGE"

# ========== آيدي الأدمن ==========
ADMIN_ID = 1755805401

# ========== ملفات البيانات ==========
DATA_FILE = "bot_data.json"

# ========== قائمة الدول ==========
COUNTRIES = {
    "🇺🇸 الولايات المتحدة": {"code": "US", "prefix": "+1"},
    "🇬🇧 بريطانيا": {"code": "UK", "prefix": "+44"},
    "🇨🇦 كندا": {"code": "CA", "prefix": "+1"},
    "🇩🇪 ألمانيا": {"code": "DE", "prefix": "+49"},
    "🇫🇷 فرنسا": {"code": "FR", "prefix": "+33"},
    "🇪🇸 إسبانيا": {"code": "ES", "prefix": "+34"},
    "🇮🇹 إيطاليا": {"code": "IT", "prefix": "+39"},
    "🇷🇺 روسيا": {"code": "RU", "prefix": "+7"},
    "🇧🇷 البرازيل": {"code": "BR", "prefix": "+55"},
    "🇮🇳 الهند": {"code": "IN", "prefix": "+91"},
    "🇦🇺 أستراليا": {"code": "AU", "prefix": "+61"},
    "🇸🇦 السعودية": {"code": "SA", "prefix": "+966"},
    "🇦🇪 الإمارات": {"code": "AE", "prefix": "+971"},
    "🇪🇬 مصر": {"code": "EG", "prefix": "+20"},
}

# ========== المواقع ==========
SITE_URLS = {
    "receive-smss.com": "https://receive-smss.com",
    "tempsms.org": "https://tempsms.org/en/",
    "sms24.me": "https://sms24.me/en/",
}

# ========== تحميل/حفظ البيانات ==========
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"subscribers": {}, "stats": {"total_numbers": 0, "total_codes": 0}}

def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

# ========== جلب الأرقام ==========
def get_numbers_from_site(site_name, country_prefix=""):
    try:
        url = SITE_URLS.get(site_name, "")
        if not url:
            return []
        
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        numbers = []
        
        if site_name == "receive-smss.com":
            elements = soup.find_all('div', class_='number-boxes-item')
            for el in elements[:10]:
                text = el.get_text(strip=True)
                nums = re.findall(r'[\+\(]?[0-9]{1,4}[\)\-\s]?[0-9]{6,12}', text)
                for num in nums:
                    clean = re.sub(r'[^0-9+]', '', num)
                    if len(clean) >= 10:
                        numbers.append(clean)
        
        elif site_name == "tempsms.org":
            elements = soup.find_all('a', href=re.compile(r'/number/'))
            for el in elements[:10]:
                text = el.get_text(strip=True)
                clean = re.sub(r'[^0-9+]', '', text)
                if len(clean) >= 10:
                    numbers.append(clean)
        
        elif site_name == "sms24.me":
            elements = soup.find_all('div', class_='col-md-3')
            for el in elements[:10]:
                text = el.get_text(strip=True)
                nums = re.findall(r'[\+\(]?[0-9]{1,4}[\)\-\s]?[0-9]{6,12}', text)
                for num in nums:
                    clean = re.sub(r'[^0-9+]', '', num)
                    if len(clean) >= 10:
                        numbers.append(clean)
        
        if country_prefix and numbers:
            numbers = [n for n in numbers if n.startswith(country_prefix)]
        
        return numbers[:5]
    except Exception as e:
        print(f"خطأ: {e}")
        return []

def get_all_numbers(country_name=""):
    all_numbers = []
    country_info = COUNTRIES.get(country_name, {})
    country_prefix = country_info.get("prefix", "")
    
    for site_name in SITE_URLS.keys():
        numbers = get_numbers_from_site(site_name, country_prefix)
        for num in numbers:
            all_numbers.append({
                'number': num,
                'site': site_name,
                'country': country_name
            })
        time.sleep(0.5)
    
    if not all_numbers:
        all_numbers = [
            {'number': '+12138068339', 'site': 'backup', 'country': 'US'},
            {'number': '+447883123456', 'site': 'backup', 'country': 'UK'},
        ]
    
    return all_numbers

# ========== فحص الرسائل ==========
def check_sms_for_number(number):
    try:
        clean_number = re.sub(r'[^0-9]', '', number)
        
        for site_name, site_url in SITE_URLS.items():
            try:
                url = f"{site_url}/sms/{clean_number}"
                headers = {'User-Agent': 'Mozilla/5.0'}
                response = requests.get(url, headers=headers, timeout=10)
                soup = BeautifulSoup(response.text, 'html.parser')
                
                sms_elements = soup.find_all('div', class_=re.compile(r'sms|message|card|alert'))
                
                for el in sms_elements:
                    text = el.get_text(strip=True)
                    if len(text) > 5:
                        codes = re.findall(r'\b\d{4,8}\b', text)
                        if codes:
                            return {
                                'success': True,
                                'code': codes[0],
                                'full_text': text[:200],
                                'site': site_name
                            }
            except:
                continue
        
        return {'success': False}
    except Exception as e:
        return {'success': False, 'error': str(e)}

# ========== دوال المشتركين ==========
def is_subscriber(user_id):
    data = load_data()
    user_id_str = str(user_id)
    if user_id_str not in data["subscribers"]:
        return False
    
    expiry = data["subscribers"][user_id_str]
    if expiry == "permanent":
        return True
    
    expiry_date = datetime.strptime(expiry, "%Y-%m-%d %H:%M:%S")
    return datetime.now() <= expiry_date

def get_subscription_status(user_id):
    data = load_data()
    user_id_str = str(user_id)
    
    if user_id_str not in data["subscribers"]:
        return "❌ *غير مشترك*"
    
    expiry = data["subscribers"][user_id_str]
    if expiry == "permanent":
        return "✅ *مشترك* (دائم)"
    
    expiry_date = datetime.strptime(expiry, "%Y-%m-%d %H:%M:%S")
    diff = expiry_date - datetime.now()
    
    if diff.total_seconds() < 0:
        return "❌ *انتهى الاشتراك*"
    
    days = diff.days
    hours = diff.seconds // 3600
    minutes = (diff.seconds % 3600) // 60
    
    if days > 0:
        return f"✅ *مشترك* (متبقي {days} يوم)"
    elif hours > 0:
        return f"✅ *مشترك* (متبقي {hours} ساعة)"
    else:
        return f"✅ *مشترك* (متبقي {minutes} دقيقة)"

# ========== مراقبة الرقم ==========
def start_number_monitoring(user_id, number, bot):
    def monitor():
        checked_messages = set()
        
        while True:
            try:
                result = check_sms_for_number(number)
                
                if result.get('success'):
                    code = result['code']
                    if code not in checked_messages:
                        checked_messages.add(code)
                        
                        code_text = f"""
╔══════════════════════════════╗
║  🔔 *تم استلام الكود!*  🔔   ║
╚══════════════════════════════╝

🔑 *الكود:* `{code}`

📞 *الرقم:* `{number}`
📡 *المصدر:* {result.get('site', 'Unknown')}

✨ يمكنك استخدام الكود الآن ✨
"""
                        
                        bot.send_message(
                            chat_id=user_id,
                            text=code_text,
                            parse_mode=ParseMode.MARKDOWN
                        )
                        
                        data = load_data()
                        data['stats']['total_codes'] = data['stats'].get('total_codes', 0) + 1
                        save_data(data)
                        break
                
                time.sleep(5)
                
            except Exception as e:
                print(f"خطأ: {e}")
                time.sleep(10)
    
    thread = threading.Thread(target=monitor, daemon=True)
    thread.start()

# ========== دوال البوت ==========
def main_menu(update, context):
    user_id = update.effective_user.id
    is_admin = (user_id == ADMIN_ID)
    
    text = """
╔══════════════════════════════╗
║  🔥 𝕍𝕀ℝ𝕋𝕌𝔸𝕃 ℕ𝕌𝕄𝔹𝔼ℝ 🔥  ║
║  📱 بوت الأرقام الوهمية  📱  ║
╚══════════════════════════════╝

✨ *أهلاً بك في البوت الاحترافي* ✨

📌 *المميزات:*
• 🎯 أرقام وهمية من 3+ مواقع
• ⚡ سرعة فائقة في جلب الأرقام
• 🔄 تحديث تلقائي كل 5 ثواني
• 🌍 دعم أكثر من 14 دولة
• 💎 نظام اشتراكات متطور

💡 *لبدء الاستخدام:*
اختر الدولة من القائمة أدناه
    """
    
    keyboard = []
    
    country_buttons = []
    for country_name in list(COUNTRIES.keys())[:7]:
        country_buttons.append(InlineKeyboardButton(country_name, callback_data=f"country_{country_name}"))
    keyboard.append(country_buttons)
    
    country_buttons2 = []
    for country_name in list(COUNTRIES.keys())[7:14]:
        country_buttons2.append(InlineKeyboardButton(country_name, callback_data=f"country_{country_name}"))
    keyboard.append(country_buttons2)
    
    keyboard.append([InlineKeyboardButton("📊 حالتي", callback_data="my_status")])
    
    if is_admin:
        keyboard.append([InlineKeyboardButton("👑 لوحة التحكم", callback_data="admin_panel")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=reply_markup)

def select_country(update, context):
    query = update.callback_query
    user_id = query.from_user.id
    
    if not is_subscriber(user_id):
        query.answer("❌ غير مشترك! تواصل مع الأدمن للاشتراك", show_alert=True)
        return
    
    country_name = query.data.replace("country_", "")
    
    loading_text = f"""
🔍 *جاري البحث عن رقم وهمي* 🔍

🌍 الدولة: {country_name}
📡 يتم البحث من 3+ مواقع...
⏱️ يرجى الانتظار 5-10 ثواني
    """
    
    query.edit_message_text(loading_text, parse_mode=ParseMode.MARKDOWN)
    
    numbers = get_all_numbers(country_name)
    
    if not numbers:
        query.edit_message_text(
            f"❌ *لا توجد أرقام متاحة حالياً لـ {country_name}*\n\n"
            f"💡 جرب دولة أخرى أو حاول مرة أخرى",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    selected = random.choice(numbers)
    
    data = load_data()
    data['stats']['total_numbers'] = data['stats'].get('total_numbers', 0) + 1
    save_data(data)
    
    number_text = f"""
╔══════════════════════════════╗
║  📞 *رقمك الوهمي جاهز*  📞   ║
╚══════════════════════════════╝

✨ `{selected['number']}` ✨

🌍 *الدولة:* {country_name}
📡 *المصدر:* {selected['site']}

⏳ *البوت يراقب الرقم الآن*
📨 *سيصلك الكود تلقائياً خلال 30-60 ثانية*

💡 *لتبديل الرقم:* اختر دولة أخرى
    """
    
    keyboard = [
        [InlineKeyboardButton("🔄 تغيير الدولة", callback_data="back_to_countries")],
        [InlineKeyboardButton("🏠 الرئيسية", callback_data="main_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    query.edit_message_text(number_text, parse_mode=ParseMode.MARKDOWN, reply_markup=reply_markup)
    
    start_number_monitoring(user_id, selected['number'], context.bot)

def my_status(update, context):
    query = update.callback_query
    user_id = query.from_user.id
    
    status = get_subscription_status(user_id)
    data = load_data()
    
    text = f"""
╔══════════════════════════════╗
║  📊 *حالة اشتراكك*  📊       ║
╚══════════════════════════════╝

{status}

📈 *إحصائيات البوت:*
• 🔢 الأرقام المولدة: {data['stats'].get('total_numbers', 0)}
• 🔑 الأكواد المستلمة: {data['stats'].get('total_codes', 0)}

💡 *للبداية:* اختر دولة من القائمة الرئيسية
    """
    
    keyboard = [[InlineKeyboardButton("🏠 الرئيسية", callback_data="main_menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=reply_markup)

def back_to_countries(update, context):
    query = update.callback_query
    user_id = query.from_user.id
    
    if not is_subscriber(user_id):
        query.answer("❌ غير مشترك!", show_alert=True)
        return
    
    text = """
🌍 *اختر الدولة* 🌍

اختر الدولة التي تريد الحصول على رقم وهمي منها:
    """
    
    keyboard = []
    country_buttons = []
    for country_name in list(COUNTRIES.keys())[:7]:
        country_buttons.append(InlineKeyboardButton(country_name, callback_data=f"country_{country_name}"))
    keyboard.append(country_buttons)
    
    country_buttons2 = []
    for country_name in list(COUNTRIES.keys())[7:14]:
        country_buttons2.append(InlineKeyboardButton(country_name, callback_data=f"country_{country_name}"))
    keyboard.append(country_buttons2)
    
    keyboard.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="main_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=reply_markup)

def cancel(update, context):
    user_id = update.effective_user.id
    if user_id == ADMIN_ID:
        context.user_data.clear()
        update.message.reply_text("🔄 تم إلغاء العملية")

# ========== إعداد Flask ==========
app = Flask(__name__)
bot = telegram.Bot(token=BOT_TOKEN)
dispatcher = Dispatcher(bot, None, use_context=True)

# تسجيل المعالجات
dispatcher.add_handler(CommandHandler("start", main_menu))
dispatcher.add_handler(CommandHandler("cancel", cancel))
dispatcher.add_handler(CallbackQueryHandler(main_menu, pattern="main_menu"))
dispatcher.add_handler(CallbackQueryHandler(select_country, pattern="country_"))
dispatcher.add_handler(CallbackQueryHandler(my_status, pattern="my_status"))
dispatcher.add_handler(CallbackQueryHandler(back_to_countries, pattern="back_to_countries"))

# أوامر الأدمن
def admin_panel(update, context):
    query = update.callback_query
    user_id = query.from_user.id
    if user_id != ADMIN_ID:
        query.answer("🔒 للأدمن فقط", show_alert=True)
        return
    
    text = """
👑 *لوحة تحكم الأدمن*

➕ إضافة مشترك - قريباً
➖ حذف مشترك - قريباً
📋 قائمة المشتركين - قريباً
    """
    query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN)

dispatcher.add_handler(CallbackQueryHandler(admin_panel, pattern="admin_panel"))

@app.route('/webhook', methods=['POST'])
def webhook():
    if request.method == 'POST':
        update = Update.de_json(request.get_json(force=True), bot)
        dispatcher.process_update(update)
        return 'OK', 200
    return 'OK', 200

@app.route('/')
def index():
    return 'Bot is running!', 200

# ========== التشغيل ==========
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000)