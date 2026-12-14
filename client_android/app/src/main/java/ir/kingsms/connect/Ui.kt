package ir.kingsms.connect

import android.content.Context
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.content.res.ColorStateList
import android.text.InputType
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

/** متن به زبان انتخاب‌شده‌ی برنامه (Prefs.lang). مثال: s("st_queue", 3) */
fun Context.s(key: String, vararg a: Any?): String = Strings.t(Prefs.lang(this), key, *a)

/** سازنده‌ی ساده‌ی رابط (بدون XML) با جهت متناسب با زبان و سازگار با تم روشن/تاریک. */
class Ui(private val c: Context) {
    val primary = 0xFF2563EB.toInt()
    fun dp(x: Int) = (x * c.resources.displayMetrics.density).toInt()
    fun lp(top: Int = 8, bottom: Int = 8) = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT)
        .apply { setMargins(0, dp(top), 0, dp(bottom)) }

    fun tv(t: String, bold: Boolean = false) = TextView(c).apply {
        text = t; textSize = if (bold) 17f else 15f
        if (bold) { setTypeface(typeface, Typeface.BOLD); setTextColor(primary) }
        layoutParams = lp(if (bold) 26 else 4, 4)
    }

    fun et(hint: String, multi: Boolean = false) = EditText(c).apply {
        this.hint = hint; layoutParams = lp(6, 6)
        if (multi) { minLines = 4; inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_MULTI_LINE }
    }

    /** دکمه‌ی رنگی با فاصله‌ی عمودی از اطراف */
    fun btn(t: String, f: () -> Unit) = Button(c).apply {
        text = t; isAllCaps = false; setTextColor(Color.WHITE)
        backgroundTintList = ColorStateList.valueOf(primary)
        layoutParams = lp(10, 10); setOnClickListener { f() }
    }

    /** کادر گوشه‌گرد با زمینه‌ی کم‌رنگ (سازگار با تم روشن و تاریک) */
    fun boxed(v: TextView) = v.apply {
        setPadding(dp(14), dp(12), dp(14), dp(12))
        background = GradientDrawable().apply { setColor(0x1F2563EB); cornerRadius = dp(14).toFloat() }
    }

    /** صفحه‌ی اسکرول‌پذیر؛ جهت چیدمان طبق زبان (فارسی راست‌به‌چپ، انگلیسی چپ‌به‌راست). */
    fun page(): Pair<ScrollView, LinearLayout> {
        val root = LinearLayout(c).apply {
            orientation = LinearLayout.VERTICAL; setPadding(dp(18), dp(14), dp(18), dp(32))
            layoutDirection = if (Strings.isRtl(Prefs.lang(c))) View.LAYOUT_DIRECTION_RTL else View.LAYOUT_DIRECTION_LTR
        }
        root.addView(logoBar())
        // واترمارک عقاب پشت همه‌ی صفحه‌ها (ثابت؛ با اسکرول جابه‌جا نمی‌شود)
        return ScrollView(c).apply { setBackgroundResource(R.drawable.bg_eagle); addView(root) } to root
    }

    /** نوار برند بالای هر صفحه: لوگوی عقاب + نام برنامه */
    fun logoBar() = LinearLayout(c).apply {
        orientation = LinearLayout.HORIZONTAL; gravity = android.view.Gravity.CENTER_VERTICAL
        layoutParams = lp(0, 6)
        addView(ImageView(c).apply { setImageResource(R.drawable.ic_eagle); layoutParams = LinearLayout.LayoutParams(dp(44), dp(44)) })
        addView(TextView(c).apply { text = "KING SMS"; textSize = 20f; setTypeface(typeface, Typeface.BOLD); setTextColor(0xFFD4AF37.toInt()); setPadding(dp(10), 0, dp(10), 0) })
    }
}
