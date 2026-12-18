import Pango from 'gi://Pango';
import PangoCairo from 'gi://PangoCairo';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';
import Clutter from 'gi://Clutter';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

const W=248;
const T=2*Math.PI;
function paint(c,rows,history,now,txt,hover=-1){
    const fg='#f9f9fa',orange='#ff7418';
    function color(hex,alpha=1){
        const v=parseInt(hex.slice(1),16);
        c.setSourceRGBA((v>>16)/255,((v>>8)&255)/255,(v&255)/255,alpha);
    }
    function box(x,y,w,h,r,bg,edge='',weight=1){
        c.newPath();
        c.arc(x+w-r,y+r,r,-T/4,0);c.arc(x+w-r,y+h-r,r,0,T/4);
        c.arc(x+r,y+h-r,r,T/4,T/2);c.arc(x+r,y+r,r,T/2,3*T/4);
        c.closePath();color(bg);c.fillPreserve();
        if(edge){color(edge);c.setLineWidth(weight);c.stroke();}else c.newPath();
    }
    function line(points,col=fg,width=1.35){
        color(col);c.setLineWidth(width);c.moveTo(...points[0]);
        for(const p of points.slice(1))c.lineTo(...p);
        c.stroke();
    }
    function dot(x,y,r,col){c.newPath();color(col);c.arc(x,y,r,0,T);c.fill();}
    function toggle(x,y,on){x-=15;
        box(x,y-7.5,30,15,7.5,on?orange:'#616162');
        dot(x+(on?22.5:7.5),y+0.55,6.2,'#595959');
        dot(x+(on?22.5:7.5),y,6.15,on?'#fffefd':'#e8e8ea');
    }
    function glyph(key,x,y){
        c.newPath();c.save();c.translate(x,y);color(fg);c.setLineWidth(1.45);
        if(key==='link'){
            c.rotate(-Math.PI/4);
            for(let i=0;i<2;i++){
                c.moveTo(-1.5,-3);c.lineTo(-5,-3);c.arcNegative(-5,0,3,-T/4,-3*T/4);c.lineTo(-1.5,3);c.stroke();c.rotate(Math.PI);
            }
            line([[-3,0],[3,0]]);
        }else if(key==='power'){
            c.arc(0,.4,5.6,-.94,Math.PI+.94);c.stroke();line([[0,-6],[0,0]]);
        }else if(key==='refresh'){
            for(let i=0;i<2;i++){
                c.arc(0,0,5.45,3.65,6);c.stroke();line([[5,-5],[5,-1.4],[1.5,-1.4]]);c.rotate(Math.PI);
            }
        }else if(key==='plus'){
            line([[-6,0],[6,0]]);line([[0,-6],[0,6]]);
        }else if(key==='layers'){
            line([[0,-6.4],[6.8,-3.3],[0,0],[-6.8,-3.3],[0,-6.4]]);
            for(const a of [0,3.2])line([[-6.8,a],[0,a+3.2],[6.8,a]]);
        }else if(key==='next')line([[-2,-4],[2,0],[-2,4]],fg,1.65);
        else{
            if(key==='up')c.rotate(Math.PI);
            line([[0,-5],[0,5]]);line([[-3.6,1.4],[0,5],[3.6,1.4]]);
        }
        c.restore();
    }
    function amount(n){
        const units=['B','KB','MB','GB','TB'];let j=0;
        while(n>=1000 && j<4){n/=1000;j++;}
        return Number(n.toFixed(n>=10?0:1))+' '+units[j];
    }
    function graph(id,y){
        const a=history.get(id)?.points||[];
        const max=Math.max(1,...a);
        c.save();c.translate(27,y);
        let x=0,v=29;
        c.moveTo(0,v);
        for(let j=0;j<a.length;j++){
            const nx=194*(j+1)/a.length,ny=29-22*a[j]/max;
            const mid=(x+nx)/2;
            c.curveTo(mid,v,mid,ny,nx,ny);x=nx;v=ny;
        }
        if(!a.length)c.lineTo(194,29);
        color('#ff7a24');c.setLineWidth(1.7);c.strokePreserve();
        c.lineTo(194,37);c.lineTo(0,37);c.closePath();c.clip();
        for(let j=0;j<37;j++){
            color('#ff7418',.54*(1-j/37));c.rectangle(0,j,194,1.03);c.fill();
        }
        c.restore();
    }
    const zones=[];
    function zone(y,h,title,args,admin=true){
        if(hover===zones.length)box(11,y+1,226,h-2,5,'#414144');
        zones.push({y,h,title,args,admin});
    }
    let bottom=46+rows.reduce((s,p)=>s+(p.on?220:p.msg?50:37),0);
    const height=bottom+69;
    c.setLineJoin(1);c.setLineCap(1);
    box(.5,10.5,247,height-11,11,'#272729','#39393a',1);
    c.moveTo(113,11);c.lineTo(124,1);c.lineTo(135,11);color('#272729');c.fill();
    line([[113,10.5],[124,1],[135,10.5]],'#39393a',1);
    txt('Perfiles VPN',14,29,15.4,true);
    let y=47;
    for(const p of rows){
        const title=p.name;
        const h=p.on?214:p.msg?44:30;
        box(9,y,230,h,8,p.on?'#29292b':'#363638',p.on?'#ff842f':'#505053',p.on?1.55:.9);
        zone(y+1,p.on?43:h-2,title+(p.on?' · Desconectar':' · Conectar'),[p.on?'off':'on',p.id]);
        const center=y+(p.on?17:15);
        glyph('link',28.5,center);txt(title,50,center-1,p.on?12.7:12.3,p.on,'left',143);
        toggle(214,center,p.on);
        if(!p.on){
            if(p.msg)txt(p.msg,20,y+33,10,false,'left',206);
            y+=h+7;continue;
        }
        const good=p.stamp>0 && now-p.stamp>=0 && now-p.stamp<180;
        dot(42,y+33,4.1,good?'#4ee676':p.msg?'#ff6262':'#ffa137');
        txt(good?'Enlace reciente':p.msg||'Esperando enlace',55,y+32,11.4,false,'left',175);
        box(17,y+46,214,108,8,'#2f2f31','#424244',1);
        const t=p.start?Math.max(0,now-p.start):0;
        const dur=[Math.floor(t/3600),Math.floor(t/60)%60,t%60].map(v=>String(v).padStart(2,'0')).join(':');
        txt('IP VPN',29,y+60,11.6);txt(p.ip,221,y+60,11.6,false,'right');
        txt('Tiempo',29,y+77,11.6);txt(dur,221,y+77,11.6,false,'right');
        graph(p.id,y+86);
        line([[25,y+124],[223,y+124]],'#424244',.8);
        line([[124,y+131],[124,y+144]],'#59595b',.7);
        glyph('down',46,y+138);txt(amount(p.rx),57,y+138,11.6);
        glyph('up',156,y+138);txt(amount(p.tx),167,y+138,11.6);
        for(const [field,text,icon,dy] of [['auto','Reconexión automática','refresh',174],['boot','Iniciar con el equipo','power',198]]){
            zone(y+dy-12,24,text+(p[field]?' activado':' desactivado'),[field,p.id,p[field]?'0':'1']);
            glyph(icon,28,y+dy);txt(text,49,y+dy,11.7,false,'left',160);
            toggle(216,y+dy,p[field]);
        }
        y+=220;
    }
    line([[10,bottom+3],[238,bottom+3]],'#505052',.8);
    for(const [pos,title,icon,cmd] of [[20,'Importar .conf','plus','choose'],[45,'Administrar perfiles','layers','manage']]){
        zone(bottom+pos-12,24,title,[cmd],false);
        glyph(icon,26,bottom+pos);txt(title,48,bottom+pos,12.3);
        if(cmd==='manage')glyph('next',227,bottom+pos);
    }
    return {height,zones};
}

export default class WGPanel extends Extension {
    enable() {
        const button = new PanelMenu.Button(0.5, 'WireGuard Connect');
        this.button = button;
        const row = new St.BoxLayout({y_align: Clutter.ActorAlign.CENTER,
            style: 'spacing: 7px; padding: 1px 8px; border-radius: 12px; background-color: rgba(128,128,128,0.24);'});
        const center = Clutter.ActorAlign.CENTER;
        row.add_child(new St.Label({text:'WG',style:'font-weight:bold;',y_align:center}));
        const label=new St.Label({text:'',y_align:center});
        const dot=new St.Widget({y_align:center});
        row.add_child(label);
        row.add_child(dot);
        button.add_child(row);
        const menu=button.menu;
        const history=new Map();
        let layout=null, cards=[], busy=false;
        const exe='/usr/local/bin/wgc2';
        const bytes=n=>{
            let i=0;
            while(n>=1024 && i<4){n/=1024;i++;}
            return n.toFixed(i?1:0)+' '+['B','KiB','MiB','GiB','TiB'][i];
        };
        function launch(args,admin=true){
            if(busy)return;
            busy=true;
            menu.close();
            const finish=msg=>{
                busy=false;layout=null;
                if(msg)Main.notify('WireGuard Connect',msg);
            };
            try{
                const cmd=admin?['/usr/bin/pkexec',exe,...args]:[exe,...args];
                const pr=Gio.Subprocess.new(cmd,Gio.SubprocessFlags.STDOUT_PIPE);
                pr.communicate_utf8_async(null,null,(p,res)=>{
                    try{
                        const [,s]=p.communicate_utf8_finish(res);
                        finish(p.get_successful()?'':s.trim()||'Cambio cancelado o fallido');
                    }catch{finish('Error de autorización');}
                });
            }catch{finish('No se pudo abrir el control');}
        }
        let profiles=[],drawing=null,hover=-1,geometry=null;
        const clear='padding: 0; margin: 0; spacing: 0; border-width: 0px; border-color: transparent; background-color: transparent; box-shadow: none; border-radius: 0;';
        menu.actor.style=clear+' -arrow-base: 0px; -arrow-rise: 0px; -arrow-border-width: 0px; -arrow-border-radius: 0px; -arrow-background-color: transparent; -arrow-border-color: transparent;';
        menu.box.style=clear;
        const scale=1;
        function draw(area){
            const c=area.get_context();
            try{
                const [w,h]=area.get_surface_size();
                c.scale(w/W,h/geometry.height);
                const txt=(s,x,y,size,bold=false,align='left',limit=0)=>{
                    const l=PangoCairo.create_layout(c);
                    const f=Pango.FontDescription.from_string('Noto Sans, DejaVu Sans');
                    f.set_absolute_size(Math.round(size*Pango.SCALE));
                    f.set_weight(bold?Pango.Weight.BOLD:Pango.Weight.NORMAL);
                    l.set_font_description(f);
                    l.set_text(String(s),-1);
                    if(limit){
                        l.set_width(limit*Pango.SCALE);
                        l.set_ellipsize(Pango.EllipsizeMode.END);
                    }
                    const [tw,th]=l.get_pixel_size();
                    c.newPath();c.moveTo(align==='right'?x-tw:x,y-th/2);
                    c.setSourceRGBA(.98,.98,.99,1);
                    PangoCairo.show_layout(c,l);
                    c.newPath();
                };
                paint(c,profiles,history,Math.floor(Date.now()/1000),txt,hover);
            }finally{c.$dispose();}
        }
        function build(data){
            drawing=null;
            menu.removeAll();
            hover=-1;
            const noop=()=>{};
            geometry=paint(new Proxy({},{get:()=>noop}),data,history,0,noop);
            const px=x=>Math.round(x*scale);
            const frame=new St.Widget({layout_manager:new Clutter.BinLayout(),
                style:clear+'width:'+px(W)+'px; height:'+px(geometry.height)+'px;'});
            const area=new St.DrawingArea({x_expand:true,y_expand:true});
            drawing=area;
            frame.add_child(area);
            area.connect('repaint',a=>{if(drawing===a)draw(a);});
            const controls=new St.BoxLayout({orientation:Clutter.Orientation.VERTICAL,x_expand:true,y_expand:true,style:clear});
            frame.add_child(controls);
            let pos=0;
            for(const [i,z] of geometry.zones.entries()){
                const gap=px(z.y)-pos;
                if(gap>0)controls.add_child(new St.Widget({style:'height:'+gap+'px;'}));
                const end=px(z.y+z.h);
                const b=new St.Button({can_focus:true,reactive:true,track_hover:true,x_expand:true,
                    accessible_name:z.title,style:clear+'height:'+(end-px(z.y))+'px;'});
                controls.add_child(b);
                pos=end;
                const highlight=()=>{
                    if(drawing!==area)return;
                    if(b.hover||b.has_key_focus())hover=i;
                    else if(hover===i)hover=-1;
                    area.queue_repaint();
                };
                b.connect('notify::hover',highlight);
                b.connect('key-focus-in',highlight);
                b.connect('key-focus-out',highlight);
                b.connect('clicked',()=>launch(z.args,z.admin));
            }
            const line=new PopupMenu.PopupBaseMenuItem({reactive:false,can_focus:false});
            line.style=clear;
            menu.addMenuItem(line);
            if(geometry.height>560){
                const scroll=new St.ScrollView({style:'width:262px;height:550px;',overlay_scrollbars:true});
                scroll.set_policy(St.PolicyType.NEVER,St.PolicyType.AUTOMATIC);
                const list=new St.BoxLayout({orientation:Clutter.Orientation.VERTICAL});
                list.add_child(frame);scroll.set_child(list);line.add_child(scroll);
            }else line.add_child(frame);
        }
        function tick(){
            let data;
            try{
                const [,b]=GLib.file_get_contents('/run/wgconnect2/status.json');
                data=JSON.parse(new TextDecoder().decode(b));
            }catch{
                label.text='Sin datos';dot.style='background-color:#fa4b4b;width:10px;height:10px;border-radius:5px;';
                return GLib.SOURCE_CONTINUE;
            }
            data.sort((a,b)=>Number(b.on)-Number(a.on));
            const now=Math.floor(Date.now()/1000);
            const good=p=>p.on && p.stamp>0 && now-p.stamp>=0 && now-p.stamp<180;
            const active=data.filter(p=>p.on);
            const first=active[0];
            label.text=first?first.name+(active.length>1?' +'+(active.length-1):''):'';
            const color=!first?'#b4b4b4':active.every(good)?'#48e579':active.some(p=>p.msg || (p.start && now-p.start>180 && !good(p)))?'#ff6262':'#ffad33';
            dot.style='width:10px;height:10px;border-radius:5px;background-color:'+color+';';
            const key=JSON.stringify(data.map(p=>[p.id,p.name,p.on,p.boot,p.auto,p.on?'':p.msg]));
            profiles=data;
            if(key!==layout && !busy){build(data);layout=key;}
            if(key!==layout)return GLib.SOURCE_CONTINUE;
            data.forEach((p,i)=>{

                if(!p.on){history.delete(p.id);return;}
                const total=p.rx+p.tx;
                let a=history.get(p.id);
                if(!a || a.start!==p.start)a={start:p.start,last:total,t:now,points:[]};
                a.points.push(Math.max(0,total-a.last)/Math.max(1,now-a.t));
                if(a.points.length>30)a.points.shift();
                a.last=total;a.t=now;history.set(p.id,a);
            });
            if(menu.isOpen && drawing)drawing.queue_repaint();
            return GLib.SOURCE_CONTINUE;
        }
        menu.connect('open-state-changed',(_m,opened)=>{if(opened && drawing)drawing.queue_repaint();});
        Main.panel.addToStatusArea(this.uuid,button,0,'right');
        tick();
        this.timer=GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT,2,tick);
    }
    disable(){
        if(this.timer)GLib.Source.remove(this.timer);
        this.timer=0;
        this.button?.destroy();
        this.button=null;
    }
}
