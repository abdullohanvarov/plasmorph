import gi,sys,threading
gi.require_version('Gtk','3.0')
gi.require_version('Gdk','3.0')
from gi.repository import Gtk as G,Gdk,GdkPixbuf as Pix,GLib,Gio
from catalog import ROOT,LIB,listing,publish,PARTS
from engine import install,STATE
import math
def style(w,css):
    if css:w.get_style_context().add_class(css)
    return w
def box(vertical=False,gap=0):
    return G.Box(orientation=G.Orientation.VERTICAL if vertical else G.Orientation.HORIZONTAL,spacing=gap)
def put(parent,w,expand=False):
    parent.pack_start(w,expand,True,0)
    return w
def label(text,css='',x=0):
    return style(G.Label(label=text,xalign=x),css)
def icon(name):
    return G.Image.new_from_icon_name(name+'-symbolic',G.IconSize.BUTTON)
def button(content,action,css=''):
    b=style(G.Button(),css)
    b.add(label(content,'strong',.5) if isinstance(content,str) else content)
    b.connect('clicked',lambda *_:action())
    return b
def pair(a,b):
    p=box(True,3)
    put(p,label(a,'strong'))
    put(p,label(b,'sub'))
    return p
def art(path,w,h,r=10):
    pix=Pix.Pixbuf.new_from_file_at_scale(str(path),w,h,w>100)
    if not r:return G.Image.new_from_pixbuf(pix)
    pix=pix.add_alpha(False,0,0,0)
    w,h=pix.get_width(),pix.get_height()
    data=bytearray(pix.get_pixels())
    stride=pix.get_rowstride()
    for i in range(r):
        for j in range(r):
            alpha=int(255*min(1,max(0,r+.5-math.hypot(r-i-.5,r-j-.5))))
            for x in (i,w-i-1):
                for y in (j,h-j-1):data[y*stride+x*4+3]=alpha
    return G.Image.new_from_pixbuf(Pix.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(data)),Pix.Colorspace.RGB,True,8,w,h,stride))
def palette(colors):
    w=box(False,6)
    for s in colors:
        loader=Pix.PixbufLoader.new_with_type('svg')
        loader.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20"><circle cx="10" cy="10" r="9" fill="{s}" stroke="#ffffff" stroke-opacity=".2"/></svg>'.encode())
        loader.close()
        dot=put(w,G.Image.new_from_pixbuf(loader.get_pixbuf()))
        dot.set_tooltip_text(s)
    return w
class Window(G.ApplicationWindow):
    def __init__(self,app):
        super().__init__(application=app,title='Plasmorph')
        self.set_icon_from_file(str(ROOT/'plasmorph.svg'))
        style(self,'plasmorph')
        self.set_default_size(970,748)
        self.set_position(G.WindowPosition.CENTER)
        self.busy=False
        self.connect('delete-event',lambda *_:self.busy)
        outer=box()
        self.add(outer)
        self.rail=put(outer,style(box(True,12),'rail'))
        self.rail.set_size_request(245,-1)
        brand=put(self.rail,box(False,11))
        put(brand,G.Image.new_from_pixbuf(Pix.Pixbuf.new_from_file_at_scale(str(ROOT/'plasmorph.svg'),37,37,True)))
        put(brand,label('Plasmorph','brand'))
        brand.set_margin_bottom(16)
        self.search=put(self.rail,G.SearchEntry(placeholder_text='Search themes'))
        self.search.set_width_chars(15)
        self.search.connect('search-changed',lambda *_:self.populate())
        self.heading=put(self.rail,label('','kicker'))
        self.heading.set_margin_top(14)
        sc=put(self.rail,G.ScrolledWindow(),True)
        sc.set_policy(G.PolicyType.NEVER,G.PolicyType.AUTOMATIC)
        self.rows=box(True,6)
        sc.add(self.rows)
        style(sc.get_child(),"list")
        for name,text,cb in [('document-open','Backups',self.backups),('list-add','Import theme',self.add_theme)]:
            row=box(False,10)
            put(row,icon(name));put(row,label(text,'strong'))
            put(self.rail,button(row,cb,'ghost' if name=='document-open' else ''))
        self.right=put(outer,box(True),True)
        sc=put(self.right,G.ScrolledWindow(),True)
        sc.set_policy(G.PolicyType.NEVER,G.PolicyType.AUTOMATIC)
        sc.set_min_content_height(420)
        self.content=box(True,16)
        for side,n in [('start',28),('end',28),('top',20),('bottom',16)]:getattr(self.content,'set_margin_'+side)(n)
        sc.add(self.content)
        self.footer=put(self.right,style(box(False,10),'actionbar'))
        self.spin=put(self.footer,G.Spinner())
        self.status=put(self.footer,label('','sub'),True)
        self.next=put(self.footer,button('Review changes  →',self.review,'primary'))
        self.choose(listing()[0])
        self.show_all()
        self.set_focus(None)
        self.spin.hide()
    def populate(self):
        for w in self.rows.get_children():w.destroy()
        q=self.search.get_text().lower()
        entries=[e for e in listing() if q in e['name'].lower()]
        self.heading.set_text('LOCAL LIBRARY    '+str(len(entries)))
        for e in entries:
            row=box(False,11)
            put(row,art(LIB/e['image'],56,42,7))
            title=pair(e['name'],'v'+e['version'])
            for item in title.get_children():item.set_max_width_chars(14);item.set_ellipsize(3)
            put(row,title,True)
            b=put(self.rows,button(row,lambda e=e:self.choose(e),'row'))
            if e['id']==self.entry['id']:style(b,'selected')
        if not entries:put(self.rows,label('No matching themes','sub'))
        self.rows.show_all()
    def choose(self,e):
        self.entry=e
        self.populate()
        for w in self.content.get_children():w.destroy()
        header=put(self.content,box(False,12))
        title=put(header,label(e['name'],'title'))
        title.set_max_width_chars(22);title.set_ellipsize(3)
        tag=put(header,label('v'+e['version'],'badge'))
        tag.set_valign(G.Align.CENTER)
        put(header,box(),True)
        put(header,palette(e['palette']))
        preview=put(self.content,button(art(LIB/e['image'],668,376,14),self.zoom,'preview'))
        preview.set_tooltip_text('Open larger preview')
        line=put(self.content,box(False,7))
        put(line,label('INSTALLATION','kicker'),True)
        put(line,label('KDE Plasma 6   ·   %.1f MB'%(e['size']/1048576),'sub'))
        group=put(self.content,box(False,10))
        group.set_homogeneous(True)
        self.modes=[]
        for i,(title,desc) in enumerate([('Clone workspace','Apply the full desktop'),('Choose parts','Mix individual elements')]):
            row=box(False,10)
            put(row,icon(['video-display','preferences-system'][i]))
            put(row,pair(title,desc),True)
            check=put(row,icon('object-select'))
            b=put(group,button(row,lambda i=i:self.mode(i),'mode'),True)
            b.set_sensitive(not i or bool(e['parts']))
            self.modes.append((b,check))
        self.options=put(self.content,box(False,7))
        self.picks=set()
        self.mode(0)
        self.content.show_all()
        self.update()
    def mode(self,i):
        self.partial=i
        for w in self.options.get_children():w.destroy()
        if i:
            for part in self.entry['parts']:
                b=put(self.options,button(part,lambda p=part:self.toggle(p),'chip'),True)
                b.set_tooltip_text({'Panel':'Replace all current panels','Widgets':'Replace desktop widgets on the primary screen'}.get(part,'Apply '+part.lower()))
        else:
            note=put(self.options,style(box(False,10),'notice'),True)
            put(note,icon('dialog-information'))
            put(note,label('Replaces your panels and desktop widgets. Settings are backed up first.'))
        self.options.show_all()
        self.update()
    def toggle(self,p):
        self.picks.symmetric_difference_update([p])
        self.update()
    def update(self):
        def mark(b,on):
            c=b.get_style_context()
            (c.add_class if on else c.remove_class)('selected')
        for i,(b,check) in enumerate(self.modes):
            mark(b,i==self.partial)
            check.set_opacity(float(i==self.partial))
        if self.partial:
            for b,p in zip(self.options.get_children(),self.entry['parts']):
                mark(b,p in self.picks)
                b.get_child().set_text(('✓ ' if p in self.picks else '')+p)
        self.next.set_sensitive(not self.partial or bool(self.picks))
        self.status.set_text(('Selected parts  ·  '+str(len(self.picks))) if self.partial else 'Full workspace  ·  '+self.entry['name'])
    def zoom(self):
        w=G.Window(title=self.entry['name'],transient_for=self,modal=True)
        g=self.get_display().get_monitor_at_window(self.get_window()).get_workarea()
        w.add(art(LIB/self.entry['image'],int(g.width*.82),int(g.height*.8),0))
        w.connect('key-press-event',lambda w,e:w.destroy() if e.keyval==Gdk.KEY_Escape else None)
        w.show_all()
    def dialog(self,title,text,ok=None,error=False):
        d=G.MessageDialog(transient_for=self,modal=True,message_type=G.MessageType.ERROR if error else G.MessageType.INFO,buttons=G.ButtonsType.CANCEL if ok else G.ButtonsType.CLOSE,text=title)
        d.format_secondary_text(text)
        if ok:d.add_button(ok,G.ResponseType.OK)
        d.set_default_response(G.ResponseType.CANCEL if ok else G.ResponseType.CLOSE)
        ret=d.run();d.destroy()
        return ret==G.ResponseType.OK
    def review(self):
        parts=[p for p in self.entry['parts'] if p in self.picks] if self.partial else None
        if parts is None:
            msg='Replace the workspace, including all panels, desktop widgets, wallpaper, colors and icons. This runs the full theme installer.'
            if self.entry['profile']=='stillwater':msg+=' It also sets Konsole and lock-screen defaults and enables mute LED sync on compatible systems.'
        else:
            msg='Apply '+', '.join(parts)+'.'
            if 'Panel' in parts:msg+=' All existing panels will be replaced.'
            if 'Widgets' in parts:msg+=' Desktop widgets on your primary screen will be replaced.'
        msg+='\n\nA settings backup will be saved. Only install trusted themes. Packages can run code as your user.'
        if self.dialog('Apply '+self.entry['name']+'?',msg,'Apply changes'):
            self.work(lambda:install(self.entry,parts,self.progress),False)
    def backups(self):
        STATE.mkdir(mode=0o700,parents=True,exist_ok=True)
        Gio.AppInfo.launch_default_for_uri(STATE.as_uri(),None)
    def add_theme(self):
        d=G.FileChooserNative.new('Import a trusted theme',self,G.FileChooserAction.OPEN,'Import','Cancel')
        f=G.FileFilter();f.set_name('Personal or Plasmorph archive');f.add_pattern('*.tar.gz');d.add_filter(f)
        if d.run()==G.ResponseType.ACCEPT:
            path=d.get_filename()
            if self.dialog('Import theme?', 'This adds the package to your local library. An existing theme with the same ID will be updated. Only import files you trust.', 'Import'):
                self.work(lambda:publish(path),True)
        d.destroy()
    def progress(self,s):
        GLib.idle_add(self.status.set_text,s)
    def work(self,fn,adding):
        self.busy=True
        self.rail.set_sensitive(False)
        self.content.set_sensitive(False)
        self.next.set_sensitive(False)
        self.spin.show();self.spin.start()
        self.status.set_text('Importing…' if adding else 'Preparing…')
        def execute():
            try:GLib.idle_add(self.finish,fn(),adding,None)
            except Exception as exc:GLib.idle_add(self.finish,None,adding,str(exc))
        threading.Thread(target=execute).start()
    def finish(self,result,adding,err):
        self.busy=False
        self.spin.stop();self.spin.hide()
        self.rail.set_sensitive(True);self.content.set_sensitive(True)
        self.update()
        if err:self.dialog('Import failed' if adding else 'Installation incomplete',err,error=True)
        elif adding:self.search.set_text('');self.choose(result)
        else:self.dialog('Changes applied','Settings backup saved in '+str(result)+'\n\nIf Plasma still shows older widgets, sign out and back in.')
def activate(app):
    if app.get_windows():app.get_windows()[0].present();return
    css=G.CssProvider();css.load_from_path(str(ROOT/'style.css'))
    G.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,G.STYLE_PROVIDER_PRIORITY_APPLICATION)
    w=Window(app)
    if '--test' in sys.argv:
        def test():
            def grab(name):
                p=Gdk.pixbuf_get_from_window(w.get_window(),0,0,*w.get_size())
                p.savev('/tmp/plasmorph-'+name+'.png','png',[],[])
            grab('main')
            w.choose(listing()[-1]);w.mode(1);w.toggle('Wallpaper');w.toggle('Panel')
            def done():grab('parts');app.quit()
            GLib.timeout_add(450,done)
        GLib.timeout_add(650,test)
if __name__=='__main__':
    app=G.Application(application_id='io.github.abdullohanvarov.Plasmorph',flags=Gio.ApplicationFlags.NON_UNIQUE if '--test' in sys.argv else Gio.ApplicationFlags.FLAGS_NONE)
    app.connect('activate',activate)
    app.run([])
