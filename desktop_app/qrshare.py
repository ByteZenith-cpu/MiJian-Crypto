from tkinter import filedialog, messagebox
from PIL import Image, ImageGrab
import qrcode
import zxingcpp
from message_codec import card, public
from i18n import lang


def export(path, token):
    qrcode.make(token, box_size=24, border=4).get_image().save(path, 'PNG')


def save(parent, token):
    path = filedialog.asksaveasfilename(parent=parent, initialfile='MiJian-QR.png',
        defaultextension='.png', filetypes=[('PNG', '*.png')])
    if path:
        try:
            export(path, token)
        except OSError:
            messagebox.showerror('MiJian', lang('保存失败，请换个位置重试。','Cannot save. Try another folder.'), parent=parent)


def decode(image):
    if image.width * image.height > 24000000 or max(image.size) > 12000:
        raise ValueError()
    codes = zxingcpp.read_barcodes(image.convert('L'), formats=zxingcpp.BarcodeFormat.QRCode)
    if len(codes) != 1:
        raise ValueError()
    value = codes[0].bytes.decode('ascii').strip()
    if not value.startswith('MJC1.') or card(public(value)) != value:
        raise ValueError()
    return value


def read_file(path):
    with Image.open(path, formats=['PNG','JPEG','BMP','WEBP']) as image:
        return decode(image)


def load(parent, clipboard=False):
    try:
        if clipboard:
            image = ImageGrab.grabclipboard()
            if isinstance(image, Image.Image):
                with image:
                    return decode(image)
            if isinstance(image, list) and len(image)==1:
                return read_file(image[0])
            raise ValueError()
        path = filedialog.askopenfilename(parent=parent, filetypes=[
            (lang('二维码图片','QR image'), '*.png *.jpg *.jpeg *.bmp *.webp')])
        if path:
            return read_file(path)
    except Exception:
        messagebox.showwarning('MiJian', lang('未识别到唯一有效的密笺名片。请截取一张清晰完整的名片二维码再试。',
            'Use a clear image containing exactly one complete MiJian card QR code.'), parent=parent)
