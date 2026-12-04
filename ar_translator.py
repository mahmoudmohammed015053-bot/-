import re

ORDINALS = {
    0: "التمهيدي (0)", 1: "الأول", 2: "الثاني", 3: "الثالث", 4: "الرابع", 5: "الخامس",
    6: "السادس", 7: "السابع", 8: "الثامن", 9: "التاسع", 10: "العاشر",
    11: "الحادي عشر", 12: "الثاني عشر", 13: "الثالث عشر", 14: "الرابع عشر", 15: "الخامس عشر",
    16: "السادس عشر", 17: "السابع عشر", 18: "الثامن عشر", 19: "التاسع عشر", 20: "العشرون",
    21: "الحادي والعشرون", 22: "الثاني والعشرون", 23: "الثالث والعشرون", 24: "الرابع والعشرون",
    25: "الخامس والعشرون", 26: "السادس والعشرون", 27: "السابع والعشرون", 28: "الثامن والعشرون",
    29: "التاسع والعشرون", 30: "الثلاثون"
}

def get_ord(n):
    return ORDINALS.get(int(n), f"رقم {n}")

def translate_log(line):
    line = line.strip()
    if not line or set(line) <= set("═─ "):
        return None

    # تجاهل الرسائل الفنية الزائدة
    skip_phrases = (
        "Auto-detected section", "Total chapters", "First pass to extract",
        "After first pass", "Starting second attempt", "Answer cache ready",
        "Round 1 using", "Round 1 discovering", "Round "
    )
    if any(p in line for p in skip_phrases):
        return None

    # ترجمة بدايات الكورسات
    if "Starting course:" in line:
        if "Python" in line:
            return "🐍 بدء حل مادة البرمجة (Python)..."
        if "JavaScript" in line:
            return "⚡ بدء حل مادة البرمجة (JavaScript)..."
        return "📘 بدء حل المادة..."

    if "Starting subject:" in line:
        return "💰 بدء حل مادة الثقافة المالية (SPX)..."

    # ترجمة المستويات (Qureo)
    m_lvl = re.search(r"Chapter \d+ \(Level (\d+)", line)
    if m_lvl:
        lvl = int(m_lvl.group(1))
        return f"🔄 جاري العمل على المستوى {get_ord(lvl)}..."

    if "Lectures completed" in line:
        return "   ✔ تم إنهاء الدروس بنجاح"

    m_done_lvl = re.search(r"Completed! — (\d+/\d+)", line)
    if m_done_lvl:
        return f"   ✅ تم إنهاء المستوى بنجاح ({m_done_lvl.group(1)}) ⭐"

    if "Completed on the first pass!" in line or "Completed after retry!" in line:
        return "   ✅ تم اجتياز اختبار المستوى بنجاح ⭐"

    if "Already completed" in line or "Test already completed" in line:
        return "   ⭐ هذا المستوى مكتمل مسبقاً"

    if "No test in this chapter" in line:
        return "   ✔ تم إنهاء المستوى بنجاح"

    # ترجمة الوحدات والدروس (SPX)
    m_unit = re.search(r"Unit (\d+) \| (\w+)", line)
    if m_unit:
        u_num = int(m_unit.group(1))
        kind = {"chapter": "درس", "review": "مراجعة", "test": "اختبار"}.get(m_unit.group(2), "جزء")
        return f"📌 الوحدة {get_ord(u_num)} — جاري حل ({kind})..."

    if "Lesson completed" in line:
        return "   ✅ تم إنهاء الدرس بنجاح ⭐"
    if "Review completed" in line:
        return "   ✅ تم إنهاء المراجعة بنجاح"
    if "Test completed at 100%" in line or "Test passed successfully" in line:
        return "   🏆 تم اجتياز الاختبار بنجاح 100%"

    # ترجمة النهاية والأخطاء
    if "fully completed" in line or "All tasks completed" in line:
        return "🎉 تم الانتهاء من المادة بالكامل بنجاح!"
    if "Logged in!" in line:
        return "✅ تم تسجيل الدخول بنجاح!"
    if "Logging in" in line:
        return "⏳ جاري تسجيل الدخول..."
    if "Stopped by user" in line:
        return "⏹ تم إيقاف التشغيل بناءً على طلبك."
    if "timed out" in line:
        return "⚠️ ضعف في الإنترنت، جاري إعادة المحاولة..."
    if "Retrying" in line:
        return "🔄 جاري إعادة المحاولة..."

    return line
