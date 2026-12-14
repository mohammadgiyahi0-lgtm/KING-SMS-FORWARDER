package ir.kingsms.connect

import android.app.Application
import androidx.appcompat.app.AppCompatDelegate

class KingApp : Application() {
    override fun onCreate() { super.onCreate(); applyTheme(Prefs.theme(this)) }

    companion object {
        /** system | light | dark؛ تغییر حالت شب، صفحه‌های باز را خودکار دوباره می‌سازد. */
        fun applyTheme(t: String) = AppCompatDelegate.setDefaultNightMode(
            when (t) { "light" -> AppCompatDelegate.MODE_NIGHT_NO; "dark" -> AppCompatDelegate.MODE_NIGHT_YES; else -> AppCompatDelegate.MODE_NIGHT_FOLLOW_SYSTEM }
        )
    }
}
