package ir.kingsms.connect

import android.Manifest
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import android.text.InputType
import android.widget.*
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import org.json.JSONArray
import org.json.JSONObject
import java.text.SimpleDateFormat
import java.time.Instant
import java.util.*

/** صفحه‌ی اصلی: فارسی/انگلیسی (راست‌چین/چپ‌چین)، تم روشن/تاریک/سیستم، شروع/توقف دریافت، گزارش و راهنما. */
class MainActivity : AppCompatActivity() {
    // اسکن QR جفت‌سازی (kingsms://pair?server=…&code=…) که داشبورد نشان می‌دهد
    private val scanLauncher = registerForActivityResult(com.journeyapps.barcodescanner.ScanContract()) { r ->
        val txt = r.contents ?: return@registerForActivityResult
        val link = ActivationLogic.parsePairUri(txt)
        if (link != null) offerPair(link) else toast(s("scan_bad"))
    }
    private lateinit var ui: Ui
    private lateinit var status: TextView
    private lateinit var recent: TextView
    private lateinit var sender: Spinner
    private lateinit var updateBox: LinearLayout
    private lateinit var receiveBtn: Button

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        if (!Prefs.consented(this)) { // اول رضایت‌نامه
            startActivity(Intent(this, ConsentActivity::class.java)); finish(); return
        }
        title = s("app_name")
        ui = Ui(this)
        val (sv, root) = ui.page(); setContentView(sv)

        status = ui.boxed(ui.tv(""))
        root.addView(ui.tv(s("status"), true)); root.addView(status)
        updateBox = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }; root.addView(updateBox)
        root.addView(ui.btn(s("sync_now")) { SyncWorker.kick(this); toast(s("sync_queued")) })
        val nav = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; layoutParams = ui.lp(0, 0) }
        for ((label, cls) in listOf(s("report_btn") to ReportActivity::class.java, s("help_btn") to HelpActivity::class.java)) {
            nav.addView(ui.btn(label) { startActivity(Intent(this, cls)) }.apply {
                layoutParams = LinearLayout.LayoutParams(0, android.view.ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply { setMargins(ui.dp(3), ui.dp(10), ui.dp(3), ui.dp(10)) }
            })
        }
        root.addView(nav)

        // --- شروع/توقف دریافت
        root.addView(ui.tv(s("receive_title"), true))
        receiveBtn = ui.btn("") { toggleReceiving() }; root.addView(receiveBtn)
        root.addView(ui.tv(s("receive_note")))

        // --- جفت‌سازی
        root.addView(ui.tv(s("pairing"), true))
        val url = ui.et(s("server_hint")).apply { setText(Prefs.server(this@MainActivity)); inputType = InputType.TYPE_TEXT_VARIATION_URI }
        val code = ui.et(s("code_hint"))
        val name = ui.et(s("name_hint")).apply { setText(Prefs.deviceName(this@MainActivity)) }
        root.addView(url); root.addView(code); root.addView(name)
        root.addView(ui.btn(s("pair_btn")) {
            val cc = code.text.toString().trim()
            if (cc.startsWith("KSC1.")) { // کد اتصال ربات: آدرس سرور داخل خود کد است؛ اگر با سرور فعلی فرق کند تأیید کاربر لازم است
                Prefs.setDeviceName(this, name.text.toString())
                ActivationLogic.parseConnectCode(cc)?.let { offerPair(it) } ?: toast(s("pair_err_code"))
            } else pair(url.text.toString(), cc, name.text.toString())
        })
        root.addView(ui.btn(s("scan_btn")) {
            scanLauncher.launch(com.journeyapps.barcodescanner.ScanOptions().setPrompt(s("scan_prompt")).setBeepEnabled(false).setOrientationLocked(false))
        })

        // --- دسترسی‌ها (با توضیح قبل از درخواست)
        root.addView(ui.tv(s("perm_title"), true))
        root.addView(ui.tv(s("perm_note")))
        root.addView(ui.btn(s("perm_btn")) {
            AlertDialog.Builder(this).setTitle(s("perm_why_title")).setMessage(s("perm_why_body"))
                .setPositiveButton(s("perm_continue")) { _, _ ->
                    ActivityCompat.requestPermissions(this, arrayOf(Manifest.permission.RECEIVE_SMS, Manifest.permission.READ_SMS, Manifest.permission.POST_NOTIFICATIONS), 1)
                }.setNegativeButton(s("cancel"), null).show()
        })
        root.addView(ui.btn(s("battery_btn")) { startActivity(Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS)) })

        // --- صدای پرداخت و حالت نمایش مخفی
        root.addView(ui.tv(s("snd_title"), true))
        root.addView(CheckBox(this).apply {
            layoutParams = ui.lp(8, 8); text = s("snd_cb"); isChecked = Prefs.sound(this@MainActivity)
            setOnCheckedChangeListener { _, v -> Prefs.setSound(this@MainActivity, v) }
        })
        root.addView(CheckBox(this).apply {
            layoutParams = ui.lp(8, 8); text = s("hide_cb"); isChecked = Prefs.hideAmounts(this@MainActivity)
            setOnCheckedChangeListener { _, v -> Prefs.setHideAmounts(this@MainActivity, v) }
        })
        val bigEt = ui.et(s("snd_big_hint")).apply { setText(Prefs.bigAmount(this@MainActivity).toString()) }
        root.addView(bigEt)
        root.addView(ui.btn(s("snd_big_save")) { Prefs.setBigAmount(this, SoundLogic.parseBig(bigEt.text.toString())); toast(s("snd_saved")) })
        root.addView(ui.btn(s("snd_test_pay")) { Notifier.testSound(this, SoundLogic.Kind.PAY) })
        root.addView(ui.btn(s("snd_test_big")) { Notifier.testSound(this, SoundLogic.Kind.BIG) })
        root.addView(ui.btn(s("snd_test_alert")) { Notifier.testSound(this, SoundLogic.Kind.ALERT) })

        // --- اختیاری: تشخیص سیم‌کارت (دو سیم‌کارت) و اعلان برنامه‌ی بانک
        root.addView(ui.btn(s("sim_btn")) {
            AlertDialog.Builder(this).setTitle(s("sim_why_title")).setMessage(s("sim_why_body"))
                .setPositiveButton(s("perm_continue")) { _, _ -> ActivityCompat.requestPermissions(this, arrayOf(Manifest.permission.READ_PHONE_STATE), 2) }
                .setNegativeButton(s("cancel"), null).show()
        })
        root.addView(ui.tv(s("notif_title"), true))
        root.addView(ui.tv(s("notif_note")))
        val pk = ui.et(s("notif_pkgs_hint")).apply { setText(Prefs.notifPackages(this@MainActivity).joinToString(",")) }
        root.addView(pk)
        root.addView(ui.btn(s("notif_save")) {
            val n = NotifLogic.parsePackages(pk.text.toString()); Prefs.setNotifPackages(this, n); toast(s("notif_saved", n.size))
        })
        val notifOn = androidx.core.app.NotificationManagerCompat.getEnabledListenerPackages(this).contains(packageName)
        root.addView(ui.btn(s(if (notifOn) "notif_on" else "notif_off")) { startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)) })

        // --- تنظیمات برنامه: زبان، تم، اعلان‌ها، حالت پایدار، آستانه‌ی صف
        root.addView(ui.tv(s("settings_title"), true))
        root.addView(ui.btn(s("lang_row", s("lang_name"))) {
            AlertDialog.Builder(this).setTitle(s("lang_pick"))
                .setSingleChoiceItems(arrayOf("فارسی", "English"), if (Prefs.lang(this) == "en") 1 else 0) { d, which ->
                    Prefs.setLang(this, if (which == 1) "en" else "fa"); d.dismiss(); recreate()
                }.show()
        })
        val themeKeys = listOf("system", "light", "dark")
        root.addView(ui.btn(s("theme_row", s("theme_" + Prefs.theme(this)))) {
            AlertDialog.Builder(this).setTitle(s("theme_pick"))
                .setSingleChoiceItems(themeKeys.map { s("theme_$it") }.toTypedArray(), themeKeys.indexOf(Prefs.theme(this))) { d, which ->
                    Prefs.setTheme(this, themeKeys[which]); d.dismiss(); KingApp.applyTheme(themeKeys[which]); recreate()
                }.show()
        })
        root.addView(CheckBox(this).apply {
            layoutParams = ui.lp(8, 8); text = s("notify_cb"); isChecked = Prefs.notify(this@MainActivity)
            setOnCheckedChangeListener { _, v -> Prefs.setNotify(this@MainActivity, v) }
        })
        root.addView(CheckBox(this).apply {
            layoutParams = ui.lp(8, 8); text = s("keepalive_cb"); isChecked = Prefs.keepAlive(this@MainActivity)
            setOnCheckedChangeListener { _, v ->
                Prefs.setKeepAlive(this@MainActivity, v)
                if (v) KeepAliveService.start(this@MainActivity) else KeepAliveService.stop(this@MainActivity)
            }
        })
        val thr = ui.et(s("threshold_hint", EdgeLogic.MAX_QUEUE_THRESHOLD)).apply {
            inputType = InputType.TYPE_CLASS_NUMBER; setText(Prefs.queueThreshold(this@MainActivity).toString())
        }
        root.addView(thr)
        root.addView(ui.btn(s("threshold_save")) {
            val v = EdgeLogic.parseThreshold(thr.text.toString())
            if (v == null) toast(s("threshold_bad", EdgeLogic.MAX_QUEUE_THRESHOLD))
            else { Prefs.setQueueThreshold(this, v); Prefs.setQueueAlerted(this, false); toast(s("threshold_ok")) }
        })

        // --- بازیابی و کشف فرستنده
        root.addView(ui.btn(s("backfill_btn")) {
            val labels = BackfillLogic.DAYS.map { s("days_n", it) }.toTypedArray()
            AlertDialog.Builder(this).setTitle(s("backfill_pick")).setItems(labels) { _, i ->
                val days = BackfillLogic.DAYS[i]
                Thread {
                    val n = Backfill.run(this, BackfillLogic.since(System.currentTimeMillis(), days))
                    runOnUiThread { toast(if (n > 0) s("backfill_ok", n) else s("backfill_none")); if (n > 0) SyncWorker.kick(this); refresh() }
                }.start()
            }.show()
        })
        root.addView(ui.btn(s("discover_btn")) {
            AlertDialog.Builder(this).setTitle(s("discover_title")).setMessage(s("discover_msg"))
                .setPositiveButton(s("perm_continue")) { _, _ ->
                    Thread {
                        val found = Backfill.discover(this)
                        val token = Prefs.token(this)
                        val res = if (found.isEmpty() || token == null) -1 else Api.call(Prefs.server(this), "/senders/suggest", token, JSONObject().put("items",
                            JSONArray().also { a -> found.forEach { (sn, n) -> a.put(JSONObject().put("sender", sn).put("count", n)) } })).first
                        runOnUiThread { toast(if (found.isEmpty() || token == null) s("discover_none") else if (res == 200) s("discover_ok", found.size) else s("discover_fail")) }
                    }.start()
                }.setNegativeButton(s("cancel"), null).show()
        })

        // --- ورود دستی
        root.addView(ui.tv(s("manual_title"), true))
        sender = Spinner(this).apply { layoutParams = ui.lp(6, 6) }; root.addView(sender)
        val body = ui.et(s("manual_body_hint"), multi = true); root.addView(body)
        root.addView(ui.btn(s("manual_btn")) {
            val sd = sender.selectedItem?.toString().orEmpty(); val b = body.text.toString().trim()
            if (sd.isEmpty() || b.isEmpty()) return@btn toast(s("manual_need"))
            AlertDialog.Builder(this).setTitle(s("preview")).setMessage(s("manual_preview", sd, b.take(300)))
                .setPositiveButton(s("send")) { _, _ -> Db.get(this).enqueue(sd, b, Instant.now().toString(), "manual"); body.setText(""); SyncWorker.kick(this); refresh() }
                .setNegativeButton(s("cancel"), null).show()
        })

        root.addView(ui.tv(s("recent_title"), true)); recent = ui.tv(""); root.addView(recent)
        SyncWorker.schedule(this)
        if (Prefs.keepAlive(this) && Prefs.token(this) != null) KeepAliveService.start(this)
    }

    override fun onResume() {
        super.onResume(); if (::status.isInitialized) refresh()
        val d = intent?.data // لینک فعال‌سازی که از دوربین/مرورگر باز شده (kingsms://pair?…)
        if (d != null && d.scheme == "kingsms") { intent.data = null; ActivationLogic.parsePairUri(d.toString())?.let { offerPair(it) } ?: toast(s("scan_bad")) }
    }

    /** هرگز بدون تأیید کاربر سرور را عوض نمی‌کند (QR بد می‌توانست پیامک‌های بانکی را به سرور مهاجم بفرستد). */
    private fun offerPair(link: ActivationLogic.PairLink) {
        if (link.server.isEmpty() || link.server == Prefs.server(this).trimEnd('/')) return pair(Prefs.server(this), link.code, Prefs.deviceName(this))
        AlertDialog.Builder(this).setMessage(s("pair_confirm", ActivationLogic.hostOf(link.server)))
            .setPositiveButton(android.R.string.ok) { _, _ -> pair(link.server, link.code, Prefs.deviceName(this)) }
            .setNegativeButton(android.R.string.cancel, null).show()
    }

    private fun toggleReceiving() {
        val on = !Prefs.receiving(this)
        if (on && !ActivationLogic.canReceive(Prefs.token(this) != null, Prefs.revoked(this))) return toast(s("locked_need_activation")) // قفل: بدون کد فعال‌سازی ربات دریافت شروع نمی‌شود
        Prefs.setReceiving(this, on)
        toast(s(if (on) "receive_started_toast" else "receive_stopped_toast")); refresh()
    }

    private fun pair(server: String, code: String, name: String) {
        if (server.isBlank() || code.isBlank()) return toast(s("pair_need"))
        Prefs.setServer(this, server); Prefs.setDeviceName(this, name)
        Thread {
            val (c, j) = Api.call(Prefs.server(this), "/pair", null, JSONObject()
                .put("code", code.trim().uppercase()).put("name", name).put("platform", "android")
                .put("app_version", BuildConfig.VERSION_NAME).put("os_version", "Android ${android.os.Build.VERSION.RELEASE}"))
            runOnUiThread {
                if (c == 200 && j != null) {
                    Prefs.setToken(this, j.getString("token"))
                    j.optJSONArray("allowed_senders")?.let { a -> Prefs.setSenders(this, (0 until a.length()).map { a.getString(it) }) }
                    val bot = ActivationLogic.parseBot(Json.toMap(j))?.let { ActivationLogic.label(it) }.orEmpty()
                    Prefs.setBot(this, bot)
                    toast(if (bot.isNotEmpty()) s("pair_ok_bot", bot) else s("pair_ok")); SyncWorker.kick(this)
                } else toast(s("pair_fail", if (c == -1) s("pair_conn") else s(ActivationLogic.errorKey(j?.optString("error")))))
                refresh()
            }
        }.start()
    }

    private fun refresh() {
        val ls = Prefs.lastSync(this)
        status.text = buildString {
            append(if (Prefs.token(this@MainActivity) == null) s("st_unpaired") else if (Prefs.revoked(this@MainActivity)) s("st_revoked") else s("st_paired"))
            Prefs.bot(this@MainActivity).takeIf { it.isNotEmpty() && Prefs.token(this@MainActivity) != null }?.let { append("\n" + s("st_bot", it)) }
            append("\n" + s(if (Prefs.receiving(this@MainActivity)) "st_receiving_on" else "st_receiving_off"))
            append("\n" + s("st_queue", Strings.num(Prefs.lang(this@MainActivity), Db.get(this@MainActivity).pending().toLong())))
            append("\n" + s("st_last_sync", if (ls == 0L) "—" else SimpleDateFormat("yyyy/MM/dd HH:mm:ss", Locale.US).format(Date(ls))))
            if (Prefs.token(this@MainActivity) != null && !Prefs.revoked(this@MainActivity)) { // نگهبان سلامت
                val hi = HealthLogic.issues(HealthProbe.snapshot(this@MainActivity))
                val txt = hi.joinToString("، ") { s(it.key) }
                append("\n" + when (HealthLogic.level(hi)) { HealthLogic.Level.OK -> s("st_health_ok"); HealthLogic.Level.WARN -> s("st_health_warn", txt); HealthLogic.Level.BAD -> s("st_health_bad", txt) })
            }
            if (Prefs.updateRequired(this@MainActivity)) append("\n" + s("st_old_version"))
            Prefs.lastError(this@MainActivity).takeIf { it.isNotEmpty() }?.let { append("\n⚠ $it") }
        }
        receiveBtn.text = s(if (Prefs.receiving(this)) "receive_stop" else "receive_start")

        updateBox.removeAllViews() // اطلاع از نسخه‌ی جدید؛ فقط لینک https
        val link = EdgeLogic.safeHttpsUrl(Prefs.updateUrl(this))
        if (Prefs.updateAvailable(this)) {
            updateBox.addView(ui.boxed(ui.tv("⬆ " + s("update_banner", Prefs.latestVersion(this)))).apply { layoutParams = ui.lp(8, 4) })
            if (link != null) updateBox.addView(ui.btn(s("update_btn")) { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(link))) })
        }

        val list = Prefs.senders(this).sorted()
        sender.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item, list)
        recent.text = Db.get(this).recent().joinToString("\n").ifEmpty { "—" }
    }

    private fun toast(t: String) = Toast.makeText(this, t, Toast.LENGTH_SHORT).show()
}
