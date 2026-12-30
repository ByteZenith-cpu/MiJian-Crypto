# 桌面端 Python 接口索引

从源码静态生成。列出入口和各模块的顶层函数、类及直接定义的方法，包含内部实现。点击签名查看源码。内部方法和平台实现可能随版本变化。

修改签名后运行 `python docs/interface_index.py`。网络协议见 [HTTP API](API.md)。

## app.py

- [`start(fn)`](../app.py#L43)
- [`frame(parent, bg=None, **kw)`](../app.py#L45)
- [`text(p, s, n=14, bold=False, fg=INK, **kw)`](../app.py#L47)
- [`button(p, s, fn, strong=False)`](../app.py#L50)
- [`field(p, height=1)`](../app.py#L54)
- [`center(w, width, height)`](../app.py#L58)
- [`focus(w)`](../app.py#L60)
- [`tray_thread(events, tray)`](../app.py#L64)
### App

- [`App.__init__(self, r, state, test=False)`](../app.py#L72)
- [`App.build_shell(self)`](../app.py#L122)
- [`App.change_language(self, event)`](../app.py#L141)
- [`App.minimize(self)`](../app.py#L160)
- [`App.close(self)`](../app.py#L163)
- [`App.copy(self, s)`](../app.py#L169)
- [`App.clipboard_matches(self, token)`](../app.py#L173)
- [`App.clear_result(self)`](../app.py#L175)
- [`App.tick(self)`](../app.py#L179)
- [`App.layout(self, name, sub)`](../app.py#L255)
- [`App.panel(self)`](../app.py#L261)
- [`App.key_label(self, action)`](../app.py#L263)
- [`App.edit_shortcuts(self)`](../app.py#L265)
- [`App.configure_keys(self, values, repeat)`](../app.py#L269)
- [`App.toggle_global_bar(self)`](../app.py#L281)
- [`App.personal(self, token=None)`](../app.py#L293)
- [`App.home(self)`](../app.py#L303)
- [`App.group_title(self)`](../app.py#L330)
- [`App.group_contacts(self)`](../app.py#L333)
- [`App.groups(self)`](../app.py#L390)
- [`App.demo(self)`](../app.py#L397)
- [`App.contacts(self, selected=None)`](../app.py#L399)
- [`App.find_contact(self, done, query='', scanned=False)`](../app.py#L436)
- [`App.dialog(self, title, width, height)`](../app.py#L460)
- [`App.add(self, old=None, done=None)`](../app.py#L465)
- [`App.mycard(self)`](../app.py#L519)
- [`App.transfer(self, importing=False)`](../app.py#L540)
- [`App.reset_key(self)`](../app.py#L543)
- [`App.forget_old(self)`](../app.py#L570)
- [`App.update_card(self, name)`](../app.py#L576)
- [`App.scan_recipient(self)`](../app.py#L593)
- [`App.quick(self)`](../app.py#L606)
- [`App.write_to(self, h)`](../app.py#L613)
- [`App.compose(self, name)`](../app.py#L617)
- [`App.decrypt(self, s=None, quiet=False)`](../app.py#L620)
- [`App.auto_check(self)`](../app.py#L649)
- [`App.set_network(self)`](../app.py#L652)
- [`App.settings(self)`](../app.py#L677)
- [`App.enable_install(self)`](../app.py#L761)
- [`App.cancel_update(self, status=None)`](../app.py#L765)
- [`App.check(self, force=False)`](../app.py#L771)
- [`App.install(self)`](../app.py#L785)

- [`main()`](../app.py#L796)

## desktop_app/account.py

- [`title()`](../desktop_app/account.py#L12)
- [`worker(sender, language, op, data, args)`](../desktop_app/account.py#L13)
- [`stop(a)`](../desktop_app/account.py#L25)
- [`notify(a, msg)`](../desktop_app/account.py#L34)
- [`persist(a, data)`](../desktop_app/account.py#L38)
- [`start(a, op, done, data=None, **args)`](../desktop_app/account.py#L43)
- [`run(a, restore=False, auto=False)`](../desktop_app/account.py#L72)
- [`startup(a)`](../desktop_app/account.py#L109)
- [`show(a)`](../desktop_app/account.py#L112)

## desktop_app/applock.py

- [`t(c, e)`](../desktop_app/applock.py#L7)
- [`derive(password, salt)`](../desktop_app/applock.py#L8)
- [`create(password, hello)`](../desktop_app/applock.py#L10)
- [`matches(data, password)`](../desktop_app/applock.py#L14)
- [`panel(root, modal=False)`](../desktop_app/applock.py#L18)
- [`label(p, s, size=14, color='#455978')`](../desktop_app/applock.py#L27)
- [`field(p, title)`](../desktop_app/applock.py#L31)
- [`button(p, title, command, primary=False)`](../desktop_app/applock.py#L36)
- [`authenticate(w, callback)`](../desktop_app/applock.py#L42)
- [`configure(app)`](../desktop_app/applock.py#L58)
- [`register(app)`](../desktop_app/applock.py#L107)
- [`lock(app)`](../desktop_app/applock.py#L116)
### Gate

- [`Gate.__init__(self, app)`](../desktop_app/applock.py#L135)
- [`Gate.cancel(self)`](../desktop_app/applock.py#L162)
- [`Gate.request(self, action=None)`](../desktop_app/applock.py#L169)
- [`Gate.lower_priority(self)`](../desktop_app/applock.py#L180)
- [`Gate.system(self)`](../desktop_app/applock.py#L182)
- [`Gate.unlock(self)`](../desktop_app/applock.py#L187)
- [`Gate.complete(self, ok)`](../desktop_app/applock.py#L198)


## desktop_app/cipherbox.py

### CipherBox

- [`CipherBox.__init__(self, parent, app, token)`](../desktop_app/cipherbox.py#L12)
- [`CipherBox.select_all(self, event=None)`](../desktop_app/cipherbox.py#L40)
- [`CipherBox.copy(self)`](../desktop_app/cipherbox.py#L46)


## desktop_app/cloud.py

### Problem


- [`check(ok, zh, en)`](../desktop_app/cloud.py#L14)
- [`request(path, c, **data)`](../desktop_app/cloud.py#L17)
- [`dump(x)`](../desktop_app/cloud.py#L39)
- [`fingerprint(x)`](../desktop_app/cloud.py#L40)
- [`crypt(c, nonce)`](../desktop_app/cloud.py#L41)
- [`wrap(c, data)`](../desktop_app/cloud.py#L46)
- [`unwrap(c, blob)`](../desktop_app/cloud.py#L52)
- [`local_data(st, c)`](../desktop_app/cloud.py#L59)
- [`merge(local, remote, base, kind)`](../desktop_app/cloud.py#L62)
- [`sync(st, restore=False)`](../desktop_app/cloud.py#L89)

## desktop_app/contactlist.py

- [`fold(s)`](../desktop_app/contactlist.py#L8)
- [`aliases(name)`](../desktop_app/contactlist.py#L12)
- [`score(term, fields)`](../desktop_app/contactlist.py#L17)
- [`search(book, query)`](../desktop_app/contactlist.py#L31)
### ContactList

- [`ContactList.__init__(self, parent, book, choose, changed, selected=None, rows=5)`](../desktop_app/contactlist.py#L42)
- [`ContactList.clear(self)`](../desktop_app/contactlist.py#L75)
- [`ContactList.filter(self, selected=None)`](../desktop_app/contactlist.py#L80)
- [`ContactList.select(self, i)`](../desktop_app/contactlist.py#L91)
- [`ContactList.move(self, delta)`](../desktop_app/contactlist.py#L98)
- [`ContactList.current(self)`](../desktop_app/contactlist.py#L104)
- [`ContactList.accept(self, event=None)`](../desktop_app/contactlist.py#L108)


## desktop_app/core.py

- [`protect(data, unlock=False)`](../desktop_app/core.py#L11)
- [`need(test, msg=None)`](../desktop_app/core.py#L25)
- [`encode(b)`](../desktop_app/core.py#L27)
- [`decode(s)`](../desktop_app/core.py#L28)
- [`raw(k)`](../desktop_app/core.py#L32)
- [`digest(b)`](../desktop_app/core.py#L33)
- [`card(k)`](../desktop_app/core.py#L34)
- [`public(s)`](../desktop_app/core.py#L37)
- [`code(s)`](../desktop_app/core.py#L47)
- [`cipher(peer, other, prefix, enc=None)`](../desktop_app/core.py#L48)
- [`seal(body, to, me)`](../desktop_app/core.py#L51)
- [`read(token, me)`](../desktop_app/core.py#L56)
- [`norm(s)`](../desktop_app/core.py#L69)
- [`contact_email(value)`](../desktop_app/core.py#L72)
- [`match(s, book)`](../desktop_app/core.py#L80)
### State

- [`State.__init__(self, root=ROOT)`](../desktop_app/core.py#L86)
- [`State._write(self, data)`](../desktop_app/core.py#L96)
- [`State.save(self)`](../desktop_app/core.py#L107)
- [`State.last_recipient(self)`](../desktop_app/core.py#L109)
- [`State.remember(self, token)`](../desktop_app/core.py#L113)
- [`State.rotate(self, *, keep_old)`](../desktop_app/core.py#L118)
- [`State.forget_previous(self)`](../desktop_app/core.py#L131)
- [`State.replacement(self, name, s)`](../desktop_app/core.py#L135)
- [`State.replace_card(self, name, s)`](../desktop_app/core.py#L142)
- [`State.edit_contact(self, old, name, email)`](../desktop_app/core.py#L150)
- [`State.add(self, name, s, email='')`](../desktop_app/core.py#L159)
- [`State.decrypt(self, s)`](../desktop_app/core.py#L170)
- [`State.author(self, sender)`](../desktop_app/core.py#L180)


## desktop_app/desktop.py

### GuiInfo


### MonitorInfo


- [`input_anchor(h=None)`](../desktop_app/desktop.py#L25)
- [`work_area(handle)`](../desktop_app/desktop.py#L42)
- [`active_work_area()`](../desktop_app/desktop.py#L50)
- [`bar_position(anchor, width, height)`](../desktop_app/desktop.py#L53)
- [`position_bar(win, anchor)`](../desktop_app/desktop.py#L59)
- [`foreground()`](../desktop_app/desktop.py#L67)
- [`frame(h)`](../desktop_app/desktop.py#L79)
- [`recognize(image)`](../desktop_app/desktop.py#L83)
- [`clipboard(limit=4096)`](../desktop_app/desktop.py#L105)

## desktop_app/groupcard.py

- [`invite(st, name, cards, limit, old)`](../desktop_app/groupcard.py#L17)
- [`receive(st, text, approve)`](../desktop_app/groupcard.py#L28)
- [`previous_label(old, new)`](../desktop_app/groupcard.py#L68)
- [`handle(app, text, quiet)`](../desktop_app/groupcard.py#L71)
- [`resend(app, name)`](../desktop_app/groupcard.py#L96)
- [`show(app, text, closed)`](../desktop_app/groupcard.py#L106)
- [`request_change(st, item)`](../desktop_app/groupcard.py#L120)
- [`inspect_request(st, text)`](../desktop_app/groupcard.py#L136)
- [`approve_change(st, request)`](../desktop_app/groupcard.py#L155)
- [`review_request(app, text)`](../desktop_app/groupcard.py#L166)
- [`start_request(app, k)`](../desktop_app/groupcard.py#L182)

## desktop_app/groupmail.py

- [`seal_group(body, cards, me, limit=5, prefix=PREFIX, meta=None)`](../desktop_app/groupmail.py#L8)
- [`read_group(token, me, details=False, prefix=PREFIX, include_meta=False)`](../desktop_app/groupmail.py#L32)

## desktop_app/groupview.py

- [`lang(zh, en)`](../desktop_app/groupview.py#L8)
### Group


- [`names(st)`](../desktop_app/groupview.py#L18)
- [`summary(st, group)`](../desktop_app/groupview.py#L21)
- [`pause(st, k, item, rev, confirmed=False)`](../desktop_app/groupview.py#L25)
- [`encrypt(st, group, body)`](../desktop_app/groupview.py#L33)
- [`open_message(st, token)`](../desktop_app/groupview.py#L46)
- [`choose(app, done, reply=None)`](../desktop_app/groupview.py#L81)

## desktop_app/hello.py

- [`guid(value)`](../desktop_app/hello.py#L8)
- [`call(obj, index, *types)`](../desktop_app/hello.py#L11)
- [`check(hr)`](../desktop_app/hello.py#L16)
- [`verify(hwnd, message)`](../desktop_app/hello.py#L19)

## desktop_app/http_transport.py

### NoRedirect

- [`NoRedirect.redirect_request(self, request, file, code, message, headers, new_url)`](../desktop_app/http_transport.py#L8)

- [`open_request(request, timeout)`](../desktop_app/http_transport.py#L12)

## desktop_app/i18n.py

- [`lang(zh, en)`](../desktop_app/i18n.py#L5)
- [`set_language(value)`](../desktop_app/i18n.py#L10)
- [`tr(text)`](../desktop_app/i18n.py#L15)

## desktop_app/inputbar.py

- [`label(parent, title, size=13, fg=GRAY, bold=False, **kw)`](../desktop_app/inputbar.py#L20)
- [`surface(app, anchor)`](../desktop_app/inputbar.py#L24)
- [`reveal(w, target)`](../desktop_app/inputbar.py#L38)
- [`notice(app, message, anchor)`](../desktop_app/inputbar.py#L47)
- [`read_bar(app, author, body, h, group=None)`](../desktop_app/inputbar.py#L62)
### InputBar

- [`InputBar.__init__(self, app, h=None, name=None)`](../desktop_app/inputbar.py#L91)
- [`InputBar.on_key(self, event)`](../desktop_app/inputbar.py#L148)
- [`InputBar.check_focus(self)`](../desktop_app/inputbar.py#L152)
- [`InputBar.reset_timer(self)`](../desktop_app/inputbar.py#L166)
- [`InputBar.fallback(self, reason)`](../desktop_app/inputbar.py#L170)
- [`InputBar.no_match(self, reason)`](../desktop_app/inputbar.py#L175)
- [`InputBar.select(self, name, previous=False)`](../desktop_app/inputbar.py#L182)
- [`InputBar.validate(self)`](../desktop_app/inputbar.py#L205)
- [`InputBar.changed(self, event=None)`](../desktop_app/inputbar.py#L215)
- [`InputBar.resize(self)`](../desktop_app/inputbar.py#L222)
- [`InputBar.groups(self)`](../desktop_app/inputbar.py#L233)
- [`InputBar.search(self)`](../desktop_app/inputbar.py#L237)
- [`InputBar.add(self)`](../desktop_app/inputbar.py#L240)
- [`InputBar.open_picker(self, dialog, adding=False)`](../desktop_app/inputbar.py#L243)
- [`InputBar.close(self)`](../desktop_app/inputbar.py#L257)
- [`InputBar.cancel(self, event=None)`](../desktop_app/inputbar.py#L264)
- [`InputBar.send(self, event=None)`](../desktop_app/inputbar.py#L271)


## desktop_app/keyeditor.py

### Editor

- [`Editor.__init__(self, app)`](../desktop_app/keyeditor.py#L15)
- [`Editor.set_key(self, action, value)`](../desktop_app/keyeditor.py#L65)
- [`Editor.cancel_record(self)`](../desktop_app/keyeditor.py#L71)
- [`Editor.record(self, action)`](../desktop_app/keyeditor.py#L77)
- [`Editor.accept(self, value)`](../desktop_app/keyeditor.py#L86)
- [`Editor.capture(self, event)`](../desktop_app/keyeditor.py#L91)
- [`Editor.escape(self, event=None)`](../desktop_app/keyeditor.py#L99)
- [`Editor.reset(self)`](../desktop_app/keyeditor.py#L104)
- [`Editor.save(self)`](../desktop_app/keyeditor.py#L110)
- [`Editor.close(self)`](../desktop_app/keyeditor.py#L123)


## desktop_app/keyshare.py

- [`request(path, data)`](../desktop_app/keyshare.py#L15)
- [`worker(pipe, path, data)`](../desktop_app/keyshare.py#L30)
- [`verified_card(result, email)`](../desktop_app/keyshare.py#L35)
- [`valid_email(email)`](../desktop_app/keyshare.py#L41)
- [`save_contact(st, email, token)`](../desktop_app/keyshare.py#L48)
- [`show(app, lookup=False)`](../desktop_app/keyshare.py#L63)
### Directory

- [`Directory.__init__(self, app, lookup)`](../desktop_app/keyshare.py#L70)
- [`Directory.display_record(self)`](../desktop_app/keyshare.py#L129)
- [`Directory.remember(self, email, expiry=None)`](../desktop_app/keyshare.py#L144)
- [`Directory.refresh_actions(self)`](../desktop_app/keyshare.py#L159)
- [`Directory.invalidate(self)`](../desktop_app/keyshare.py#L170)
- [`Directory.address(self)`](../desktop_app/keyshare.py#L180)
- [`Directory.begin(self, action)`](../desktop_app/keyshare.py#L182)
- [`Directory.finish(self)`](../desktop_app/keyshare.py#L195)
- [`Directory.send(self, path, email, action, pin=None)`](../desktop_app/keyshare.py#L211)
- [`Directory.result(self, path, email, action, res)`](../desktop_app/keyshare.py#L246)
- [`Directory.stop(self)`](../desktop_app/keyshare.py#L297)
- [`Directory.cleanup(self)`](../desktop_app/keyshare.py#L305)
- [`Directory.close(self)`](../desktop_app/keyshare.py#L309)


## desktop_app/mac_native.py

- [`activate()`](../desktop_app/mac_native.py#L9)
- [`restore(pid)`](../desktop_app/mac_native.py#L12)
- [`foreground()`](../desktop_app/mac_native.py#L16)
- [`active_work_area()`](../desktop_app/mac_native.py#L21)
- [`frame(pid)`](../desktop_app/mac_native.py#L29)
- [`input_anchor(h=None)`](../desktop_app/mac_native.py#L33)
- [`position_bar(win, anchor)`](../desktop_app/mac_native.py#L38)
- [`GetClipboardSequenceNumber()`](../desktop_app/mac_native.py#L46)
- [`clipboard(limit=4096)`](../desktop_app/mac_native.py#L49)
- [`copy(value)`](../desktop_app/mac_native.py#L53)
- [`recognize(image)`](../desktop_app/mac_native.py#L58)
- [`enabled()`](../desktop_app/mac_native.py#L74)
- [`set_enabled(value)`](../desktop_app/mac_native.py#L75)
### MenuActions

- [`MenuActions.choose_(self, sender)`](../desktop_app/mac_native.py#L87)

### Tray

- [`Tray.__init__(self, events, icon)`](../desktop_app/mac_native.py#L92)
- [`Tray.refresh_language(self)`](../desktop_app/mac_native.py#L99)
- [`Tray.stop(self)`](../desktop_app/mac_native.py#L108)

### Pair


- [`four(s)`](../desktop_app/mac_native.py#L117)
### NativeWindow

- [`NativeWindow.__init__(self, events)`](../desktop_app/mac_native.py#L123)
- [`NativeWindow.receive(self, _, event, user)`](../desktop_app/mac_native.py#L130)
- [`NativeWindow.register(self, slot, value)`](../desktop_app/mac_native.py#L135)
- [`NativeWindow.release(self, slot)`](../desktop_app/mac_native.py#L144)
- [`NativeWindow.close(self)`](../desktop_app/mac_native.py#L145)


## desktop_app/mac_store.py

- [`key(create)`](../desktop_app/mac_store.py#L10)
- [`protect(data, unlock=False)`](../desktop_app/mac_store.py#L26)

## desktop_app/migration.py

- [`identity(value)`](../desktop_app/migration.py#L20)
- [`payload_bytes(state, include_contacts)`](../desktop_app/migration.py#L25)
- [`derive(password, salt)`](../desktop_app/migration.py#L34)
- [`encode_backup(state, include_contacts, mode, password)`](../desktop_app/migration.py#L38)
- [`pack(state, include_contacts)`](../desktop_app/migration.py#L50)
- [`export_file(state, path, include_contacts, mode='legacy', password='')`](../desktop_app/migration.py#L58)
- [`read_file(path)`](../desktop_app/migration.py#L73)
- [`unpack(blob, transfer_code)`](../desktop_app/migration.py#L77)
- [`validate(plain)`](../desktop_app/migration.py#L102)
### ImportPlan

- [`ImportPlan.__init__(self, state, blob, transfer_code)`](../desktop_app/migration.py#L115)
- [`ImportPlan.commit(self, state)`](../desktop_app/migration.py#L144)


## desktop_app/network.py

- [`guard(event, args)`](../desktop_app/network.py#L12)
- [`local_path(path)`](../desktop_app/network.py#L23)
- [`mac_release(base)`](../desktop_app/network.py#L36)
- [`worker(pipe, base, language='zh')`](../desktop_app/network.py#L52)
- [`receive(pipe, progress=None)`](../desktop_app/network.py#L72)
### UpdateTask

- [`UpdateTask.__init__(self, events)`](../desktop_app/network.py#L90)
- [`UpdateTask.start(self, base)`](../desktop_app/network.py#L95)
- [`UpdateTask.stop(self)`](../desktop_app/network.py#L117)


## desktop_app/notes.py

- [`password(value)`](../desktop_app/notes.py#L14)
- [`_cipher(secret, salt, nonce)`](../desktop_app/notes.py#L20)
- [`lock(body, phrase, confirm)`](../desktop_app/notes.py#L26)
- [`unlock(token, phrase)`](../desktop_app/notes.py#L36)

## desktop_app/notewindow.py

### NoteWindow

- [`NoteWindow.__init__(self, app, token=None)`](../desktop_app/notewindow.py#L12)
- [`NoteWindow.center(self)`](../desktop_app/notewindow.py#L59)
- [`NoteWindow.text_area(self, height)`](../desktop_app/notewindow.py#L67)
- [`NoteWindow.entry(self)`](../desktop_app/notewindow.py#L74)
- [`NoteWindow.button(self, title, fn, primary=False)`](../desktop_app/notewindow.py#L85)
- [`NoteWindow.reset_timeout(self, event=None)`](../desktop_app/notewindow.py#L91)
- [`NoteWindow.close(self)`](../desktop_app/notewindow.py#L95)
- [`NoteWindow.apply(self)`](../desktop_app/notewindow.py#L101)
- [`NoteWindow.finish(self, plain, cipher=None)`](../desktop_app/notewindow.py#L116)


## desktop_app/qrshare.py

- [`export(path, token)`](../desktop_app/qrshare.py#L9)
- [`save(parent, token)`](../desktop_app/qrshare.py#L13)
- [`decode(image)`](../desktop_app/qrshare.py#L23)
- [`read_file(path)`](../desktop_app/qrshare.py#L35)
- [`load(parent, clipboard=False)`](../desktop_app/qrshare.py#L40)

## desktop_app/recipient_scan.py

- [`resolve(text, book)`](../desktop_app/recipient_scan.py#L15)
- [`group_title(text)`](../desktop_app/recipient_scan.py#L25)
- [`target(text, st)`](../desktop_app/recipient_scan.py#L28)
- [`bounds(a, b)`](../desktop_app/recipient_scan.py#L51)
- [`capture_line(rect)`](../desktop_app/recipient_scan.py#L57)
### Selection

- [`Selection.__init__(self, app, done)`](../desktop_app/recipient_scan.py#L88)
- [`Selection.begin(self, e)`](../desktop_app/recipient_scan.py#L120)
- [`Selection.draw(self, e)`](../desktop_app/recipient_scan.py#L125)
- [`Selection.close_overlay(self)`](../desktop_app/recipient_scan.py#L130)
- [`Selection.cancel(self, event=None)`](../desktop_app/recipient_scan.py#L135)
- [`Selection.finish(self, e)`](../desktop_app/recipient_scan.py#L143)
- [`Selection.read(self, rect)`](../desktop_app/recipient_scan.py#L157)
- [`Selection.complete(self, text)`](../desktop_app/recipient_scan.py#L168)


## desktop_app/shortcuts.py

- [`split(value)`](../desktop_app/shortcuts.py#L19)
- [`combine(mods, key)`](../desktop_app/shortcuts.py#L23)
- [`display(value)`](../desktop_app/shortcuts.py#L27)
- [`spec(value)`](../desktop_app/shortcuts.py#L30)
- [`validate(values)`](../desktop_app/shortcuts.py#L34)
- [`load(data)`](../desktop_app/shortcuts.py#L56)
- [`event_value(event)`](../desktop_app/shortcuts.py#L70)
### NativeWindow

- [`NativeWindow.__init__(self, events)`](../desktop_app/shortcuts.py#L85)
- [`NativeWindow.dispatch(self, hwnd, msg, wp, lp)`](../desktop_app/shortcuts.py#L98)
- [`NativeWindow.register(self, slot, value)`](../desktop_app/shortcuts.py#L103)
- [`NativeWindow.release(self, slot)`](../desktop_app/shortcuts.py#L106)
- [`NativeWindow.close(self)`](../desktop_app/shortcuts.py#L108)

### Bindings

- [`Bindings.__init__(self, backend, values)`](../desktop_app/shortcuts.py#L119)
- [`Bindings.acquire(self, value)`](../desktop_app/shortcuts.py#L135)
- [`Bindings.missing(self)`](../desktop_app/shortcuts.py#L139)
- [`Bindings.action(self, slot)`](../desktop_app/shortcuts.py#L141)
- [`Bindings.apply(self, values, persist)`](../desktop_app/shortcuts.py#L143)
- [`Bindings.close(self)`](../desktop_app/shortcuts.py#L169)


## desktop_app/startup.py

- [`command()`](../desktop_app/startup.py#L9)
- [`enabled()`](../desktop_app/startup.py#L12)
- [`set_enabled(enable)`](../desktop_app/startup.py#L19)

## desktop_app/toolbar.py

- [`toolbar_position(box, offset)`](../desktop_app/toolbar.py#L10)
- [`global_box()`](../desktop_app/toolbar.py#L15)
### Toolbar

- [`Toolbar.__init__(self, app)`](../desktop_app/toolbar.py#L20)
- [`Toolbar.refresh_language(self)`](../desktop_app/toolbar.py#L57)
- [`Toolbar.hide(self)`](../desktop_app/toolbar.py#L62)
- [`Toolbar.poll(self)`](../desktop_app/toolbar.py#L67)
- [`Toolbar.refresh(self)`](../desktop_app/toolbar.py#L71)
- [`Toolbar.show(self, h, box)`](../desktop_app/toolbar.py#L93)
- [`Toolbar.hover(self, e)`](../desktop_app/toolbar.py#L101)
- [`Toolbar.press(self, e)`](../desktop_app/toolbar.py#L107)
- [`Toolbar.move(self, e)`](../desktop_app/toolbar.py#L137)
- [`Toolbar.release(self, e)`](../desktop_app/toolbar.py#L147)


## desktop_app/transferwindow.py

- [`button(parent, title, fn, primary=False)`](../desktop_app/transferwindow.py#L11)
### Transfer

- [`Transfer.__init__(self, app, importing=False)`](../desktop_app/transferwindow.py#L17)
- [`Transfer.heading(self, title)`](../desktop_app/transferwindow.py#L26)
- [`Transfer.info(self, message, color=GRAY)`](../desktop_app/transferwindow.py#L30)
- [`Transfer.home(self)`](../desktop_app/transferwindow.py#L33)
- [`Transfer.enable(self)`](../desktop_app/transferwindow.py#L60)
- [`Transfer.toggle(self)`](../desktop_app/transferwindow.py#L63)
- [`Transfer.export(self)`](../desktop_app/transferwindow.py#L72)
- [`Transfer.choose(self)`](../desktop_app/transferwindow.py#L91)
- [`Transfer.import_form(self, blob, name)`](../desktop_app/transferwindow.py#L103)
- [`Transfer.preview(self, blob)`](../desktop_app/transferwindow.py#L126)


## desktop_app/tray.py

### IconData


### Tray

- [`Tray.__init__(self, events, icon)`](../desktop_app/tray.py#L26)
- [`Tray.init(self)`](../desktop_app/tray.py#L28)
- [`Tray.refresh_language(self)`](../desktop_app/tray.py#L43)
- [`Tray.menu(self, hwnd)`](../desktop_app/tray.py#L47)
- [`Tray.handler(self, hwnd, msg, wp, lp)`](../desktop_app/tray.py#L68)
- [`Tray.stop(self)`](../desktop_app/tray.py#L78)
- [`Tray.updated(self, version)`](../desktop_app/tray.py#L81)


## desktop_app/upgrade.py

- [`require_online()`](../desktop_app/upgrade.py#L13)
- [`download(name, limit, progress=None, release=None)`](../desktop_app/upgrade.py#L20)
- [`version(v)`](../desktop_app/upgrade.py#L51)
- [`verify(manifest, sig, payload=None)`](../desktop_app/upgrade.py#L54)
- [`check(base=VERSION, force=False, progress=None)`](../desktop_app/upgrade.py#L64)
- [`install(item)`](../desktop_app/upgrade.py#L77)
- [`replace(dest)`](../desktop_app/upgrade.py#L89)
