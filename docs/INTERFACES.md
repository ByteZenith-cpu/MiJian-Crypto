# 桌面端 Python 接口索引

从源码静态生成。列出入口和各模块的顶层函数、类及直接定义的方法，包含内部实现。点击签名查看源码。内部方法和平台实现可能随版本变化。

修改签名后运行 `python docs/interface_index.py`。网络协议见 [HTTP API](API.md)。

## app.py

- [`start(fn)`](../app.py#L27)
- [`tray_thread(events, tray)`](../app.py#L29)
### App

- [`App.__init__(self, r, state, test=False)`](../app.py#L39)
- [`App.build_shell(self)`](../app.py#L89)
- [`App.change_language(self, event)`](../app.py#L91)
- [`App.minimize(self)`](../app.py#L94)
- [`App.close(self)`](../app.py#L97)
- [`App.copy(self, s)`](../app.py#L103)
- [`App.clipboard_matches(self, token)`](../app.py#L105)
- [`App.clear_result(self)`](../app.py#L107)
- [`App.tick(self)`](../app.py#L109)
- [`App.layout(self, name, sub)`](../app.py#L111)
- [`App.panel(self)`](../app.py#L113)
- [`App.key_label(self, action)`](../app.py#L115)
- [`App.edit_shortcuts(self)`](../app.py#L117)
- [`App.configure_keys(self, values, repeat)`](../app.py#L119)
- [`App.toggle_global_bar(self)`](../app.py#L121)
- [`App.personal(self, token=None)`](../app.py#L123)
- [`App.home(self)`](../app.py#L125)
- [`App.group_title(self)`](../app.py#L127)
- [`App.group_contacts(self)`](../app.py#L130)
- [`App.groups(self)`](../app.py#L133)
- [`App.files(self)`](../app.py#L136)
- [`App.demo(self)`](../app.py#L142)
- [`App.contacts(self, selected=None)`](../app.py#L144)
- [`App.find_contact(self, done, query='', scanned=False)`](../app.py#L146)
- [`App.dialog(self, title, width, height)`](../app.py#L148)
- [`App.add(self, old=None, done=None, *, sender=None)`](../app.py#L150)
- [`App.mycard(self)`](../app.py#L152)
- [`App.transfer(self, importing=False)`](../app.py#L154)
- [`App.reset_key(self)`](../app.py#L156)
- [`App.forget_old(self)`](../app.py#L158)
- [`App.update_card(self, name)`](../app.py#L160)
- [`App.scan_recipient(self)`](../app.py#L162)
- [`App.quick(self)`](../app.py#L164)
- [`App.write_to(self, h)`](../app.py#L166)
- [`App.compose(self, name, *, anchor=None)`](../app.py#L168)
- [`App.decrypt(self, s=None, quiet=False)`](../app.py#L170)
- [`App.auto_check(self)`](../app.py#L172)
- [`App.set_network(self)`](../app.py#L174)
- [`App.settings(self)`](../app.py#L176)
- [`App.enable_install(self)`](../app.py#L178)
- [`App.cancel_update(self, status=None)`](../app.py#L180)
- [`App.check(self, force=False)`](../app.py#L182)
- [`App.install(self)`](../app.py#L184)

- [`main()`](../app.py#L186)

## desktop_app/account.py

- [`title()`](../desktop_app/account.py#L13)
- [`stop(a)`](../desktop_app/account.py#L14)
- [`notify(a, msg)`](../desktop_app/account.py#L23)
- [`persist(a, data)`](../desktop_app/account.py#L27)
- [`start(a, op, done, data=None, **args)`](../desktop_app/account.py#L30)
- [`run(a, restore=False, auto=False)`](../desktop_app/account.py#L62)
- [`startup(a)`](../desktop_app/account.py#L103)
- [`show(a)`](../desktop_app/account.py#L106)

## desktop_app/account_worker.py

- [`worker(sender, language, op, data, args)`](../desktop_app/account_worker.py#L6)

## desktop_app/app_platform.py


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
- [`register(app)`](../desktop_app/applock.py#L106)
- [`lock(app)`](../desktop_app/applock.py#L115)
### Gate

- [`Gate.__init__(self, app)`](../desktop_app/applock.py#L134)
- [`Gate.cancel(self)`](../desktop_app/applock.py#L161)
- [`Gate.request(self, action=None)`](../desktop_app/applock.py#L168)
- [`Gate.lower_priority(self)`](../desktop_app/applock.py#L179)
- [`Gate.system(self)`](../desktop_app/applock.py#L181)
- [`Gate.unlock(self)`](../desktop_app/applock.py#L186)
- [`Gate.complete(self, ok)`](../desktop_app/applock.py#L197)


## desktop_app/bar_drag.py

### Fixed

- [`Fixed.position(self, width, height)`](../desktop_app/bar_drag.py#L12)

### Placement

- [`Placement.__init__(self, app, window, platform, key, automatic)`](../desktop_app/bar_drag.py#L20)
- [`Placement.bind(self, *widgets)`](../desktop_app/bar_drag.py#L35)
- [`Placement.show_menu(self, event)`](../desktop_app/bar_drag.py#L43)
- [`Placement.press(self, event)`](../desktop_app/bar_drag.py#L46)
- [`Placement.move(self, event)`](../desktop_app/bar_drag.py#L50)
- [`Placement.release(self, event)`](../desktop_app/bar_drag.py#L62)
- [`Placement.reset(self)`](../desktop_app/bar_drag.py#L71)
- [`Placement.save(self, point)`](../desktop_app/bar_drag.py#L76)


## desktop_app/cipherbox.py

### CipherBox

- [`CipherBox.__init__(self, parent, app, token)`](../desktop_app/cipherbox.py#L12)
- [`CipherBox.select_all(self, event=None)`](../desktop_app/cipherbox.py#L40)
- [`CipherBox.copy(self)`](../desktop_app/cipherbox.py#L46)


## desktop_app/cloud.py

### LegacyBackup


- [`sync(st, restore=False, *, upgrade_legacy=False)`](../desktop_app/cloud.py#L11)

## desktop_app/compact_widgets.py

- [`label(parent, title, size=13, fg=GRAY, bold=False, **kw)`](../desktop_app/compact_widgets.py#L12)

## desktop_app/contact_page.py

- [`contacts(self, selected=None)`](../desktop_app/contact_page.py#L15)
- [`find_contact(self, done, query='', scanned=False)`](../desktop_app/contact_page.py#L54)
- [`add(self, old=None, done=None, *, sender=None)`](../desktop_app/contact_page.py#L80)
- [`update_card(self, name)`](../desktop_app/contact_page.py#L143)

## desktop_app/contact_rules.py

- [`norm(s)`](../desktop_app/contact_rules.py#L5)
- [`contact_email(value)`](../desktop_app/contact_rules.py#L8)
- [`match(s, book)`](../desktop_app/contact_rules.py#L16)

## desktop_app/contact_store.py

- [`contact_name(self, token)`](../desktop_app/contact_store.py#L8)
- [`last_recipient(self)`](../desktop_app/contact_store.py#L12)
- [`remember(self, token)`](../desktop_app/contact_store.py#L18)
- [`replacement(self, name, s)`](../desktop_app/contact_store.py#L24)
- [`replace_card(self, name, s)`](../desktop_app/contact_store.py#L33)
- [`edit_contact(self, old, name, email)`](../desktop_app/contact_store.py#L42)
- [`add(self, name, s, email='')`](../desktop_app/contact_store.py#L52)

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

### State

- [`State.__init__(self, root=ROOT)`](../desktop_app/core.py#L11)
- [`State._write(self, data)`](../desktop_app/core.py#L21)
- [`State.commit(self, account)`](../desktop_app/core.py#L24)
- [`State.save(self)`](../desktop_app/core.py#L33)
- [`State.contact_name(self, token)`](../desktop_app/core.py#L35)
- [`State.last_recipient(self)`](../desktop_app/core.py#L37)
- [`State.remember(self, token)`](../desktop_app/core.py#L39)
- [`State.rotate(self, *, keep_old)`](../desktop_app/core.py#L41)
- [`State.forget_previous(self)`](../desktop_app/core.py#L43)
- [`State.replacement(self, name, s)`](../desktop_app/core.py#L45)
- [`State.replace_card(self, name, s)`](../desktop_app/core.py#L47)
- [`State.edit_contact(self, old, name, email)`](../desktop_app/core.py#L49)
- [`State.add(self, name, s, email='')`](../desktop_app/core.py#L51)
- [`State.open_private(self, token)`](../desktop_app/core.py#L53)
- [`State.decrypt(self, s)`](../desktop_app/core.py#L55)
- [`State.author(self, sender)`](../desktop_app/core.py#L57)


## desktop_app/desktop.py

### GuiInfo


### MonitorInfo


- [`input_anchor(h=None)`](../desktop_app/desktop.py#L26)
- [`area_at(x, y)`](../desktop_app/desktop.py#L43)
- [`work_area(handle)`](../desktop_app/desktop.py#L47)
- [`active_work_area()`](../desktop_app/desktop.py#L55)
- [`bar_position(anchor, width, height)`](../desktop_app/desktop.py#L58)
- [`position_bar(win, anchor)`](../desktop_app/desktop.py#L66)
- [`foreground()`](../desktop_app/desktop.py#L74)
- [`frame(h)`](../desktop_app/desktop.py#L86)
- [`recognize(image)`](../desktop_app/desktop.py#L90)
- [`clipboard(limit=4096, *, strip=True)`](../desktop_app/desktop.py#L112)

## desktop_app/desktop_events.py

- [`copy(self, s)`](../desktop_app/desktop_events.py#L12)
- [`clipboard_matches(self, token)`](../desktop_app/desktop_events.py#L18)
- [`clear_result(self)`](../desktop_app/desktop_events.py#L22)
- [`tick(self)`](../desktop_app/desktop_events.py#L28)

## desktop_app/directory_client.py

- [`request(path, data)`](../desktop_app/directory_client.py#L12)
- [`worker(pipe, path, data)`](../desktop_app/directory_client.py#L27)
- [`verified_card(result, email)`](../desktop_app/directory_client.py#L32)
- [`valid_email(email)`](../desktop_app/directory_client.py#L38)
- [`save_contact(st, email, token)`](../desktop_app/directory_client.py#L45)

## desktop_app/file_codec.py

### FileError


### Cancelled


- [`require(valid, reason='format')`](../desktop_app/file_codec.py#L33)
- [`read_exact(stream, count)`](../desktop_app/file_codec.py#L38)
- [`derive(phrase, salt)`](../desktop_app/file_codec.py#L44)
- [`envelope(recipient, phrase)`](../desktop_app/file_codec.py#L48)
- [`unwrap(mode, wrapped, phrase, identities)`](../desktop_app/file_codec.py#L57)
### Header

- [`Header.encoded(self)`](../desktop_app/file_codec.py#L79)
- [`Header.total(self)`](../desktop_app/file_codec.py#L83)
- [`Header.parse(cls, stream, length)`](../desktop_app/file_codec.py#L88)
- [`Header.cipher(self, key, index)`](../desktop_app/file_codec.py#L95)

- [`inspect(path)`](../desktop_app/file_codec.py#L102)
- [`encrypt_record(stream, header, key, index, payload)`](../desktop_app/file_codec.py#L108)
- [`decrypt_record(stream, header, key, index, size)`](../desktop_app/file_codec.py#L114)
- [`open_header(stream, phrase, identities)`](../desktop_app/file_codec.py#L122)
- [`process(source, target, *, decrypt=False, recipient=None, phrase='', identities=(), directory=False, progress=lambda done, total: None, cancelled=lambda: False)`](../desktop_app/file_codec.py#L131)

## desktop_app/file_window.py

### FileWindow

- [`FileWindow.__init__(self, app)`](../desktop_app/file_window.py#L17)
- [`FileWindow.destroyed(self, event)`](../desktop_app/file_window.py#L83)
- [`FileWindow.close(self, event=None)`](../desktop_app/file_window.py#L87)
- [`FileWindow.drop(self, event, decrypt)`](../desktop_app/file_window.py#L94)
- [`FileWindow.choose(self, decrypt)`](../desktop_app/file_window.py#L101)
- [`FileWindow.select_file(self, path, decrypt)`](../desktop_app/file_window.py#L105)
- [`FileWindow.choose_contact(self)`](../desktop_app/file_window.py#L124)
- [`FileWindow.refresh(self)`](../desktop_app/file_window.py#L135)
- [`FileWindow.run(self)`](../desktop_app/file_window.py#L161)
- [`FileWindow.poll(self)`](../desktop_app/file_window.py#L217)


## desktop_app/group_page.py

- [`group_title(self)`](../desktop_app/group_page.py#L12)
- [`group_contacts(self)`](../desktop_app/group_page.py#L16)
- [`groups(self)`](../desktop_app/group_page.py#L130)

## desktop_app/group_session.py

### Group


- [`names(st)`](../desktop_app/group_session.py#L15)
- [`member(st, gid, c)`](../desktop_app/group_session.py#L18)
- [`summary(st, group)`](../desktop_app/group_session.py#L25)
- [`pause(st, k, item, rev, confirmed=False)`](../desktop_app/group_session.py#L28)
- [`encrypt(st, group, body)`](../desktop_app/group_session.py#L35)
- [`open_message(st, token)`](../desktop_app/group_session.py#L48)

## desktop_app/groupcard.py

- [`previous_label(old, new)`](../desktop_app/groupcard.py#L12)
- [`handle(app, text, quiet)`](../desktop_app/groupcard.py#L15)
- [`resend(app, name)`](../desktop_app/groupcard.py#L40)
- [`show(app, text, closed)`](../desktop_app/groupcard.py#L46)
- [`review_request(app, text)`](../desktop_app/groupcard.py#L56)
- [`start_request(app, k)`](../desktop_app/groupcard.py#L72)

## desktop_app/groupmail.py

- [`seal_group(body, cards, me, limit=5, prefix=PREFIX, meta=None)`](../desktop_app/groupmail.py#L9)
- [`read_group(token, me, details=False, prefix=PREFIX, include_meta=False)`](../desktop_app/groupmail.py#L33)

## desktop_app/groupview.py

- [`edit(app, done, reply=None)`](../desktop_app/groupview.py#L8)
- [`saved_group(st, k)`](../desktop_app/groupview.py#L133)
- [`choose(app, done, reply=None)`](../desktop_app/groupview.py#L138)
- [`pick(app, done, groups=False)`](../desktop_app/groupview.py#L150)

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

## desktop_app/identity_keys.py

- [`rotate(self, *, keep_old)`](../desktop_app/identity_keys.py#L9)
- [`forget_previous(self)`](../desktop_app/identity_keys.py#L23)
### PrivateMessage


- [`open_private(self, token)`](../desktop_app/identity_keys.py#L35)
- [`decrypt(self, s)`](../desktop_app/identity_keys.py#L50)
- [`author(self, sender)`](../desktop_app/identity_keys.py#L55)

## desktop_app/identity_page.py

- [`mycard(self)`](../desktop_app/identity_page.py#L14)
- [`transfer(self, importing=False)`](../desktop_app/identity_page.py#L38)
- [`reset_key(self)`](../desktop_app/identity_page.py#L43)
- [`forget_old(self)`](../desktop_app/identity_page.py#L72)

## desktop_app/inputbar.py

- [`surface(app, anchor, position_key)`](../desktop_app/inputbar.py#L18)
- [`reveal(w, target)`](../desktop_app/inputbar.py#L36)
- [`notice(app, message, anchor)`](../desktop_app/inputbar.py#L45)
- [`read_bar(app, author, body, h, group=None, *, private=None)`](../desktop_app/inputbar.py#L60)
### InputBar

- [`InputBar.__init__(self, app, h=None, name=None, *, anchor=None)`](../desktop_app/inputbar.py#L117)
- [`InputBar.on_key(self, event)`](../desktop_app/inputbar.py#L166)
- [`InputBar.fallback(self, reason)`](../desktop_app/inputbar.py#L170)
- [`InputBar.no_match(self, reason)`](../desktop_app/inputbar.py#L175)
- [`InputBar.reply_to(self, name, sender)`](../desktop_app/inputbar.py#L182)
- [`InputBar.select(self, name, previous=False)`](../desktop_app/inputbar.py#L201)
- [`InputBar.validate(self)`](../desktop_app/inputbar.py#L224)
- [`InputBar.changed(self, event=None)`](../desktop_app/inputbar.py#L237)
- [`InputBar.resize(self)`](../desktop_app/inputbar.py#L244)
- [`InputBar.groups(self)`](../desktop_app/inputbar.py#L254)
- [`InputBar.search(self)`](../desktop_app/inputbar.py#L257)
- [`InputBar.add(self)`](../desktop_app/inputbar.py#L260)
- [`InputBar.open_picker(self, dialog, adding=False)`](../desktop_app/inputbar.py#L263)
- [`InputBar.close(self)`](../desktop_app/inputbar.py#L273)
- [`InputBar.cancel(self, event=None)`](../desktop_app/inputbar.py#L281)
- [`InputBar.send(self, event=None)`](../desktop_app/inputbar.py#L288)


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

- [`show(app, lookup=False)`](../desktop_app/keyshare.py#L11)
### Directory

- [`Directory.__init__(self, app, lookup)`](../desktop_app/keyshare.py#L18)
- [`Directory.display_record(self)`](../desktop_app/keyshare.py#L77)
- [`Directory.remember(self, email, expiry=None)`](../desktop_app/keyshare.py#L92)
- [`Directory.refresh_actions(self)`](../desktop_app/keyshare.py#L106)
- [`Directory.invalidate(self)`](../desktop_app/keyshare.py#L117)
- [`Directory.address(self)`](../desktop_app/keyshare.py#L129)
- [`Directory.begin(self, action)`](../desktop_app/keyshare.py#L131)
- [`Directory.finish(self)`](../desktop_app/keyshare.py#L144)
- [`Directory.send(self, path, email, action, pin=None)`](../desktop_app/keyshare.py#L160)
- [`Directory.result(self, path, email, action, res)`](../desktop_app/keyshare.py#L195)
- [`Directory.stop(self)`](../desktop_app/keyshare.py#L246)
- [`Directory.cleanup(self)`](../desktop_app/keyshare.py#L254)
- [`Directory.close(self)`](../desktop_app/keyshare.py#L258)

- [`hub(app)`](../desktop_app/keyshare.py#L264)

## desktop_app/local_storage.py

- [`protect(data, unlock=False)`](../desktop_app/local_storage.py#L8)
- [`load_account(path)`](../desktop_app/local_storage.py#L24)
- [`write_account(path, data)`](../desktop_app/local_storage.py#L28)

## desktop_app/mac_native.py

- [`activate()`](../desktop_app/mac_native.py#L9)
- [`restore(pid)`](../desktop_app/mac_native.py#L12)
- [`foreground()`](../desktop_app/mac_native.py#L16)
- [`active_work_area()`](../desktop_app/mac_native.py#L21)
- [`area_at(x, y)`](../desktop_app/mac_native.py#L29)
- [`frame(pid)`](../desktop_app/mac_native.py#L32)
- [`input_anchor(h=None)`](../desktop_app/mac_native.py#L36)
- [`position_bar(win, anchor)`](../desktop_app/mac_native.py#L41)
- [`GetClipboardSequenceNumber()`](../desktop_app/mac_native.py#L53)
- [`clipboard(limit=4096, *, strip=True)`](../desktop_app/mac_native.py#L56)
- [`copy(value)`](../desktop_app/mac_native.py#L61)
- [`recognize(image)`](../desktop_app/mac_native.py#L66)
- [`enabled()`](../desktop_app/mac_native.py#L82)
- [`set_enabled(value)`](../desktop_app/mac_native.py#L83)
### MenuActions

- [`MenuActions.choose_(self, sender)`](../desktop_app/mac_native.py#L95)

### Tray

- [`Tray.__init__(self, events, icon)`](../desktop_app/mac_native.py#L100)
- [`Tray.refresh_language(self)`](../desktop_app/mac_native.py#L107)
- [`Tray.stop(self)`](../desktop_app/mac_native.py#L116)

### Pair


- [`four(s)`](../desktop_app/mac_native.py#L125)
### NativeWindow

- [`NativeWindow.__init__(self, events)`](../desktop_app/mac_native.py#L131)
- [`NativeWindow.receive(self, _, event, user)`](../desktop_app/mac_native.py#L138)
- [`NativeWindow.register(self, slot, value)`](../desktop_app/mac_native.py#L143)
- [`NativeWindow.release(self, slot)`](../desktop_app/mac_native.py#L152)
- [`NativeWindow.close(self)`](../desktop_app/mac_native.py#L153)


## desktop_app/mac_store.py

- [`key(create)`](../desktop_app/mac_store.py#L10)
- [`protect(data, unlock=False)`](../desktop_app/mac_store.py#L26)

## desktop_app/message_actions.py

- [`personal(self, token=None)`](../desktop_app/message_actions.py#L12)
- [`scan_recipient(self)`](../desktop_app/message_actions.py#L24)
- [`quick(self)`](../desktop_app/message_actions.py#L39)
- [`write_to(self, h)`](../desktop_app/message_actions.py#L48)
- [`compose(self, name, *, anchor=None)`](../desktop_app/message_actions.py#L54)
- [`decrypt(self, s=None, quiet=False)`](../desktop_app/message_actions.py#L59)

## desktop_app/message_codec.py

- [`need(test, msg=None)`](../desktop_app/message_codec.py#L5)
- [`encode(b)`](../desktop_app/message_codec.py#L7)
- [`decode(s)`](../desktop_app/message_codec.py#L8)
- [`raw(k)`](../desktop_app/message_codec.py#L12)
- [`digest(b)`](../desktop_app/message_codec.py#L13)
- [`card(k)`](../desktop_app/message_codec.py#L14)
- [`public(s)`](../desktop_app/message_codec.py#L17)
- [`code(s)`](../desktop_app/message_codec.py#L27)
- [`cipher(peer, other, prefix, enc=None)`](../desktop_app/message_codec.py#L28)
- [`seal(body, to, me)`](../desktop_app/message_codec.py#L33)
- [`read(token, me)`](../desktop_app/message_codec.py#L38)

## desktop_app/message_limits.py

- [`capacity(chars, members=0, versioned=True)`](../desktop_app/message_limits.py#L3)

## desktop_app/migration.py

- [`identity(value)`](../desktop_app/migration.py#L21)
- [`payload_bytes(state, include_contacts)`](../desktop_app/migration.py#L26)
- [`derive(password, salt)`](../desktop_app/migration.py#L35)
- [`encode_backup(state, include_contacts, mode, password)`](../desktop_app/migration.py#L39)
- [`pack(state, include_contacts)`](../desktop_app/migration.py#L51)
- [`export_file(state, path, include_contacts, mode='legacy', password='')`](../desktop_app/migration.py#L59)
- [`read_file(path)`](../desktop_app/migration.py#L74)
- [`unpack(blob, transfer_code)`](../desktop_app/migration.py#L78)
- [`validate(plain)`](../desktop_app/migration.py#L103)
### ImportPlan

- [`ImportPlan.__init__(self, state, blob, transfer_code)`](../desktop_app/migration.py#L116)
- [`ImportPlan.commit(self, state)`](../desktop_app/migration.py#L145)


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

- [`NoteWindow.__init__(self, app, token=None)`](../desktop_app/notewindow.py#L14)
- [`NoteWindow.render(self, token)`](../desktop_app/notewindow.py#L30)
- [`NoteWindow.timeout_label(self)`](../desktop_app/notewindow.py#L79)
- [`NoteWindow.switch(self, reading)`](../desktop_app/notewindow.py#L83)
- [`NoteWindow.paste(self)`](../desktop_app/notewindow.py#L90)
- [`NoteWindow.center(self)`](../desktop_app/notewindow.py#L99)
- [`NoteWindow.text_area(self, height)`](../desktop_app/notewindow.py#L107)
- [`NoteWindow.entry(self)`](../desktop_app/notewindow.py#L118)
- [`NoteWindow.button(self, title, fn, primary=False)`](../desktop_app/notewindow.py#L129)
- [`NoteWindow.reset_timeout(self, event=None)`](../desktop_app/notewindow.py#L135)
- [`NoteWindow.close(self)`](../desktop_app/notewindow.py#L139)
- [`NoteWindow.apply(self)`](../desktop_app/notewindow.py#L145)
- [`NoteWindow.finish(self, plain, cipher=None)`](../desktop_app/notewindow.py#L160)


## desktop_app/onboarding.py

- [`show(app)`](../desktop_app/onboarding.py#L7)

## desktop_app/policy_links.py

- [`links(parent, offline, *, website=False)`](../desktop_app/policy_links.py#L17)
- [`first_use(root, state, *, shown_by_installer=False)`](../desktop_app/policy_links.py#L34)

## desktop_app/preferences_page.py

- [`set_network(self)`](../desktop_app/preferences_page.py#L13)
- [`settings(self)`](../desktop_app/preferences_page.py#L39)

## desktop_app/private_reply.py

- [`add_action(app, window, message)`](../desktop_app/private_reply.py#L9)
- [`_reply(app, window, message)`](../desktop_app/private_reply.py#L25)

## desktop_app/qrshare.py

- [`export(path, token)`](../desktop_app/qrshare.py#L9)
- [`save(parent, token)`](../desktop_app/qrshare.py#L13)
- [`decode(image)`](../desktop_app/qrshare.py#L23)
- [`read_file(path)`](../desktop_app/qrshare.py#L35)
- [`load(parent, clipboard=False)`](../desktop_app/qrshare.py#L40)

## desktop_app/reading.py

- [`size(app)`](../desktop_app/reading.py#L7)
- [`pack_text(widget, panel)`](../desktop_app/reading.py#L10)
- [`fit(widget, window, body)`](../desktop_app/reading.py#L17)
- [`settings(app, parent)`](../desktop_app/reading.py#L37)

## desktop_app/recipient_scan.py

- [`resolve(text, book)`](../desktop_app/recipient_scan.py#L17)
- [`group_title(text)`](../desktop_app/recipient_scan.py#L27)
- [`target(text, st)`](../desktop_app/recipient_scan.py#L30)
- [`bounds(a, b)`](../desktop_app/recipient_scan.py#L53)
- [`capture_line(rect)`](../desktop_app/recipient_scan.py#L59)
### Selection

- [`Selection.__init__(self, app, done)`](../desktop_app/recipient_scan.py#L90)
- [`Selection.begin(self, e)`](../desktop_app/recipient_scan.py#L122)
- [`Selection.draw(self, e)`](../desktop_app/recipient_scan.py#L127)
- [`Selection.close_overlay(self)`](../desktop_app/recipient_scan.py#L132)
- [`Selection.cancel(self, event=None)`](../desktop_app/recipient_scan.py#L137)
- [`Selection.finish(self, e)`](../desktop_app/recipient_scan.py#L145)
- [`Selection.read(self, rect)`](../desktop_app/recipient_scan.py#L159)
- [`Selection.complete(self, text)`](../desktop_app/recipient_scan.py#L170)


## desktop_app/roster_protocol.py

- [`save_roster(st, groups, key, prior)`](../desktop_app/roster_protocol.py#L16)
- [`invite(st, name, cards, limit, old, replacement=None)`](../desktop_app/roster_protocol.py#L31)
- [`receive(st, text, approve)`](../desktop_app/roster_protocol.py#L43)
- [`request_change(st, item)`](../desktop_app/roster_protocol.py#L85)
- [`inspect_request(st, text)`](../desktop_app/roster_protocol.py#L101)
- [`approve_change(st, request)`](../desktop_app/roster_protocol.py#L120)
- [`resend_token(st, item)`](../desktop_app/roster_protocol.py#L131)

## desktop_app/shell_view.py

- [`build_shell(self)`](../desktop_app/shell_view.py#L15)
- [`change_language(self, event)`](../desktop_app/shell_view.py#L36)
- [`layout(self, name, sub)`](../desktop_app/shell_view.py#L55)
- [`panel(self)`](../desktop_app/shell_view.py#L63)
- [`home(self)`](../desktop_app/shell_view.py#L67)
- [`demo(self)`](../desktop_app/shell_view.py#L106)
- [`dialog(self, title, width, height)`](../desktop_app/shell_view.py#L111)

## desktop_app/shortcut_settings.py

- [`key_label(self, action)`](../desktop_app/shortcut_settings.py#L10)
- [`edit_shortcuts(self)`](../desktop_app/shortcut_settings.py#L14)
- [`configure_keys(self, values, repeat)`](../desktop_app/shortcut_settings.py#L20)
- [`toggle_global_bar(self)`](../desktop_app/shortcut_settings.py#L33)

## desktop_app/shortcuts.py

- [`split(value)`](../desktop_app/shortcuts.py#L19)
- [`combine(mods, key)`](../desktop_app/shortcuts.py#L23)
- [`display(value)`](../desktop_app/shortcuts.py#L27)
- [`spec(value)`](../desktop_app/shortcuts.py#L30)
- [`validate(values)`](../desktop_app/shortcuts.py#L34)
- [`load(data)`](../desktop_app/shortcuts.py#L56)
- [`event_value(event)`](../desktop_app/shortcuts.py#L72)
### NativeWindow

- [`NativeWindow.__init__(self, events)`](../desktop_app/shortcuts.py#L89)
- [`NativeWindow.dispatch(self, hwnd, msg, wp, lp)`](../desktop_app/shortcuts.py#L102)
- [`NativeWindow.register(self, slot, value)`](../desktop_app/shortcuts.py#L107)
- [`NativeWindow.release(self, slot)`](../desktop_app/shortcuts.py#L110)
- [`NativeWindow.close(self)`](../desktop_app/shortcuts.py#L112)

### Bindings

- [`Bindings.__init__(self, backend, values)`](../desktop_app/shortcuts.py#L123)
- [`Bindings.acquire(self, value)`](../desktop_app/shortcuts.py#L139)
- [`Bindings.missing(self)`](../desktop_app/shortcuts.py#L143)
- [`Bindings.action(self, slot)`](../desktop_app/shortcuts.py#L145)
- [`Bindings.apply(self, values, persist)`](../desktop_app/shortcuts.py#L147)
- [`Bindings.close(self)`](../desktop_app/shortcuts.py#L173)


## desktop_app/snapshot_codec.py

### Problem


- [`check(ok, zh, en)`](../desktop_app/snapshot_codec.py#L8)
- [`dump(x)`](../desktop_app/snapshot_codec.py#L10)
- [`fingerprint(x)`](../desktop_app/snapshot_codec.py#L11)
- [`crypt(c, nonce)`](../desktop_app/snapshot_codec.py#L12)
- [`wrap(c, data)`](../desktop_app/snapshot_codec.py#L17)
- [`unwrap(c, blob)`](../desktop_app/snapshot_codec.py#L23)

## desktop_app/startup.py

- [`command()`](../desktop_app/startup.py#L9)
- [`enabled()`](../desktop_app/startup.py#L12)
- [`set_enabled(enable)`](../desktop_app/startup.py#L19)

## desktop_app/sync_client.py

- [`request(path, c, **data)`](../desktop_app/sync_client.py#L9)

## desktop_app/sync_merge.py

- [`local_data(st, c)`](../desktop_app/sync_merge.py#L6)
- [`merge(local, remote, base, kind)`](../desktop_app/sync_merge.py#L9)

## desktop_app/toolbar.py

- [`toolbar_position(box, offset)`](../desktop_app/toolbar.py#L14)
- [`global_box()`](../desktop_app/toolbar.py#L19)
### Toolbar

- [`Toolbar.__init__(self, app)`](../desktop_app/toolbar.py#L24)
- [`Toolbar.refresh_language(self)`](../desktop_app/toolbar.py#L64)
- [`Toolbar.hide(self)`](../desktop_app/toolbar.py#L70)
- [`Toolbar.poll(self)`](../desktop_app/toolbar.py#L75)
- [`Toolbar.refresh(self)`](../desktop_app/toolbar.py#L79)
- [`Toolbar.show(self, h, box)`](../desktop_app/toolbar.py#L101)
- [`Toolbar.hover(self, e)`](../desktop_app/toolbar.py#L109)
- [`Toolbar.press(self, e)`](../desktop_app/toolbar.py#L115)
- [`Toolbar.move(self, e)`](../desktop_app/toolbar.py#L146)
- [`Toolbar.release(self, e)`](../desktop_app/toolbar.py#L156)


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


## desktop_app/ui_widgets.py

- [`frame(parent, bg=None, **kw)`](../desktop_app/ui_widgets.py#L7)
- [`text(p, s, n=14, bold=False, fg=INK, **kw)`](../desktop_app/ui_widgets.py#L9)
- [`button(p, s, fn, strong=False)`](../desktop_app/ui_widgets.py#L12)
- [`field(p, height=1)`](../desktop_app/ui_widgets.py#L16)
- [`center(w, width, height)`](../desktop_app/ui_widgets.py#L20)
- [`focus(w)`](../desktop_app/ui_widgets.py#L22)

## desktop_app/update_actions.py

- [`auto_check(self)`](../desktop_app/update_actions.py#L10)
- [`enable_install(self)`](../desktop_app/update_actions.py#L15)
- [`cancel_update(self, status=None)`](../desktop_app/update_actions.py#L21)
- [`check(self, force=False)`](../desktop_app/update_actions.py#L29)
- [`install(self)`](../desktop_app/update_actions.py#L45)
- [`handle_event(self, kind, v)`](../desktop_app/update_actions.py#L59)

## desktop_app/upgrade.py

- [`require_online()`](../desktop_app/upgrade.py#L14)
- [`download(name, limit, progress=None, release=None)`](../desktop_app/upgrade.py#L21)
- [`version(v)`](../desktop_app/upgrade.py#L52)
- [`verify(manifest, sig, payload=None)`](../desktop_app/upgrade.py#L55)
- [`check(base=VERSION, force=False, progress=None)`](../desktop_app/upgrade.py#L65)
- [`install(item)`](../desktop_app/upgrade.py#L78)
- [`replace(dest)`](../desktop_app/upgrade.py#L90)
