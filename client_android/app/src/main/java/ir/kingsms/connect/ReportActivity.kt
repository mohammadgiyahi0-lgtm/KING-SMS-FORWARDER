package ir.kingsms.connect

import android.os.Bundle
import android.view.ViewGroup
import android.widget.LinearLayout
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity

/** گزارش فروشگاه از GET /report (امروز، دیروز، ۷ و ۳۰ روز). مبالغ ریال؛ فقط نتیجه‌ی اعلام‌شده‌ی سرور. */
class ReportActivity : AppCompatActivity() {
    private lateinit var ui: Ui
    private lateinit var statusTv: TextView
    private lateinit var out: LinearLayout
    private var seq = 0 // پاسخ درخواست قدیمی روی نتیجه‌ی جدید نمی‌نشیند

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        title = s("report_title")
        ui = Ui(this); val (sv, root) = ui.page(); setContentView(sv)
        root.addView(ui.tv(s("report_title"), true))
        val bar = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; layoutParams = ui.lp(6, 6) }
        for (r in ReportLogic.RANGES) {
            bar.addView(ui.btn(s("rng_$r")) { load(r) }.apply {
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply { setMargins(ui.dp(3), 0, ui.dp(3), 0) }
            })
        }
        root.addView(bar)
        statusTv = ui.tv(""); root.addView(statusTv)
        out = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }; root.addView(out)
        root.addView(ui.btn(s("back")) { finish() })
        load("today")
    }

    private fun load(range: String) {
        val token = Prefs.token(this); val server = Prefs.server(this)
        out.removeAllViews()
        if (token == null || server.isEmpty()) { statusTv.text = s("rep_not_paired"); return }
        statusTv.text = s("rep_loading")
        val my = ++seq
        Thread {
            val (code, j) = Api.call(server, ReportLogic.path(range), token)
            val res = ReportLogic.interpret(code, j?.let { Json.toMap(it) })
            runOnUiThread { if (my == seq && !isFinishing && !isDestroyed) show(res) }
        }.start()
    }

    private fun show(res: ReportLogic.Result) {
        val lang = Prefs.lang(this)
        fun n(v: Long) = Strings.num(lang, v)
        when (res) {
            is ReportLogic.Result.Err -> statusTv.text = Strings.t(lang, "rep_err_" + res.kind, res.status)
            is ReportLogic.Result.Ok -> {
                val r = res.report
                statusTv.text = ""
                out.addView(ui.tv(s("rep_period", r.shop.ifEmpty { "—" }, r.from, r.to)))
                out.addView(ui.boxed(ui.tv(ReportLogic.TOTAL_KEYS.joinToString("\n") { k -> "${s("rep_$k")}: ${n(r.totals.getValue(k))}" })).apply { layoutParams = ui.lp(10, 10) })
                out.addView(ui.tv(s("rep_device", n(r.queue))))
                if (r.daily.isNotEmpty()) {
                    out.addView(ui.tv(s("rep_daily"), true))
                    out.addView(ui.tv(r.daily.joinToString("\n") { d -> s("rep_day_line", d.date, n(d.received), n(d.confirmed), n(d.needsReview)) }))
                }
            }
        }
    }
}
