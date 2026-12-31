# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the clerk safely save and exit during a live shift?
"""Shared validation for the pause menu, shift menu and automatic saves."""
from datetime import datetime
import CampaignStore as S


def blocked(c):
    g=c.g
    if getattr(c,'page',None)=='postbox':
        return 'Posta gözünden bakış bitince kayıt yapılabilir.'
    if g.sale.busy:
        return 'Önce satış işlemini tamamla veya iptal et.'
    if g.flying or (g.order and g.peeled):
        return 'Pul ve zarf işlemi tamamlanana kadar bekle.'
    if g.order:
        if g.press.phase=='carry':
            return 'Elindeki zarfı işle veya sağ tıkla geri koy.'
        return 'Önce pres işlemini tamamla veya iptal et.'
    if c.placement.active:
        return 'Önce yerleştirmeyi tamamla veya iptal et.'
    if c.link.active:
        return 'Önce bağlantıyı tamamla veya iptal et.'
    if g.night.events.active:
        return 'Gece olayı bitince kayıt yapılabilir.'
    return ''


class Saves:
    def __init__(self,path,quit_game):
        self.path=path
        self.quit_game=quit_game
        self.failed=self.quitting=False
        try:
            self.last=datetime.fromtimestamp(path.stat().st_mtime)
        except (OSError,ValueError,OverflowError):
            self.last=None

    def rows(self,c):
        reason=blocked(c)
        ready=not reason and not self.quitting
        rows=[('Devam et',c.back),('Kaydet',c.manual_save if ready else None),
              ('Arayüzü gizle   /   Tab ile geri aç',c.toggle_display if ready else None)]
        rows.append(('Son kayıt   '+self.last.strftime('%d.%m.%Y   %H:%M:%S')
                     if self.last else 'Henüz kayıt yok',None))
        if reason:
            rows.append((reason,None))
        if self.failed:
            rows.append(('Kaydedilemedi. Dosya erişimini ve boş alanı kontrol et.',None))
            rows.append(('Kayıt için tekrar dene',c.manual_save if ready else None))
        rows.append(('Kaydet ve çık',c.exit_game if ready else None))
        return rows

    def write(self,c,*,automatic=False,exit_after=False):
        if self.quitting:
            return False
        reason=blocked(c)
        if reason:
            if not automatic:
                c.message(reason)
            return False
        try:
            S.save(self.path,S.encode(c))
        except Exception as exc:
            # Never let a disk or serialization error unregister the Unreal tick.
            self.failed=True
            c.save_delay=8.
            c.message('Kayıt başarısız. Oyun açık kaldı.' if c.page=='pause' else
                      'Kayıt başarısız. Esc menüsünden tekrar dene.')
            print('CAMPAIGN save failed',type(exc).__name__)
            return False
        self.failed=False
        self.last=datetime.now()
        c.save_delay=8. if automatic else 10.
        if exit_after:
            self.quitting=True
            self.quit_game()
        elif not automatic:
            c.message('Vardiya kaydedildi')
        return True
