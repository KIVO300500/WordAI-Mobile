from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.utils import get_color_from_hex as rgba
from kivy.storage.jsonstore import JsonStore
from kivy.uix.spinner import Spinner
from pathlib import Path
import threading
import engine as e

class WordAI(App):
    def build(self):
        self.title='Word AI'; Window.clearcolor=rgba(e.BG)
        self.lang='en'; self.length=5; self.check=True; self.topic='Random'; self.ai=e.AI(); self.seen=set(); self.gen=0
        self.store=JsonStore(str(Path(self.user_data_dir)/'stats.json'))
        self.stats=self.store.get('stats') if self.store.exists('stats') else dict(played=0,won=0,streak=0)
        self.rootbox=BoxLayout(orientation='vertical',padding=dp(10),spacing=dp(5))
        self.new(); return self.rootbox
    def button(self,text,action,color=e.CHIP,**kw):
        b=Button(text=text,background_normal='',background_down='',background_color=rgba(color),font_size=sp(14),**kw)
        b.bind(on_release=lambda *_:action()); return b
    def label(self,text,**kw):
        l=Label(text=text,font_size=sp(14),**kw); l.bind(size=lambda w,v:setattr(w,'text_size',v)); l.halign='center'; l.valign='middle'; return l
    def bar(self,height):
        b=BoxLayout(spacing=dp(4),size_hint_y=None,height=dp(height)); self.rootbox.add_widget(b); return b
    def change(self,attr,value):
        setattr(self,attr,value); self.new()
    def new(self):
        self.gen+=1; gen=self.gen; self.tr=self.lang=='tr'; self.answer=''; self.round={}; self.row=0; self.letters=[]; self.hints=[]; self.states={}; self.over=False; self.loading=True
        self.rootbox.clear_widgets(); bar=self.bar(40); bar.add_widget(self.label('WORD AI',bold=True)); bar.add_widget(self.button('AI / Settings',self.settings))
        bar=self.bar(38)
        for code,name in [('en','English'),('tr','Türkçe')]: bar.add_widget(self.button(name,lambda c=code:self.change('lang',c),e.ACCENT if code==self.lang else e.CHIP))
        bar=self.bar(36)
        for n in (4,5,6,7): bar.add_widget(self.button(str(n),lambda n=n:self.change('length',n),e.ACCENT if n==self.length else e.CHIP))
        self.msg=self.label('Loading…',size_hint_y=None,height=dp(38)); self.rootbox.add_widget(self.msg)
        self.board=GridLayout(cols=self.length,rows=6,spacing=dp(4),size_hint_y=1); self.rootbox.add_widget(self.board); self.tiles=[]
        for r in range(6):
            row=[]
            for c in range(self.length):
                b=Button(text='',background_normal='',background_color=rgba(e.CHIP),font_size=sp(23),bold=True); self.board.add_widget(b); row.append(b)
            self.tiles.append(row)
        self.hintlabel=self.label('',size_hint_y=None,height=dp(64)); self.rootbox.add_widget(self.hintlabel)
        self.keys={}
        for keys in (e.TR_ROWS if self.tr else e.EN_ROWS):
            bar=self.bar(43)
            for k in keys:
                b=self.button('↵' if k=='ENTER' else '⌫' if k=='DEL' else e.upper(k,self.tr),lambda k=k:self.press(k),e.KEY_BG); bar.add_widget(b); self.keys[k]=b
        bar=self.bar(40); self.hintbtn=self.button('Hint (2)',self.hint); bar.add_widget(self.hintbtn); bar.add_widget(self.button('New game',self.new,e.ACCENT)); self.checkbtn=self.button('Check: ON' if self.check else 'Check: OFF',self.toggle); bar.add_widget(self.checkbtn)
        self.statlabel=self.label('',size_hint_y=None,height=dp(24)); self.rootbox.add_widget(self.statlabel); self.showstats()
        if self.ai.enabled:
            lang,length,topic,tr=self.lang,self.length,self.topic,self.tr
            def work():
                rd=self.ai.new_round(length,tr,e.TURKISH_ALPHABET if tr else e.ENGLISH_ALPHABET,topic)
                Clock.schedule_once(lambda dt:self.ready(gen,rd),0)
            threading.Thread(target=work,daemon=True).start()
        else: self.ready(gen,None)
    def ready(self,gen,rd):
        if gen!=self.gen:return
        if not rd:
            pool=e.ANSWERS[self.lang][self.length]; fresh=[w for w in pool if (self.lang,w) not in self.seen]
            if not fresh: self.seen.difference_update((self.lang,w) for w in pool); fresh=pool
            import random
            w=random.choice(fresh); self.seen.add((self.lang,w)); rd={'word':w,'meaning':e.TR_MEANING.get(w) if self.tr else None}
        self.round=rd; self.answer=rd['word']; self.loading=False
        for row in self.tiles: row[0].text=e.upper(self.answer[0],self.tr); row[0].color=rgba(e.GREEN)
        self.activate(); self.msg.text=f'Guess the {self.length}-letter word!'
        if not self.tr and not rd.get('meaning'):
            word=self.answer
            def work():
                d=e.english_definition(word)
                Clock.schedule_once(lambda dt:self.round.update(meaning=d) if d and gen==self.gen else None,0)
            threading.Thread(target=work,daemon=True).start()
    def activate(self):
        self.letters=[self.answer[0]]; b=self.tiles[self.row][0]; b.color=rgba(e.WHITE); b.background_color=rgba(e.GREEN)
    def toggle(self):
        self.check=not self.check; self.checkbtn.text='Check: ON' if self.check else 'Check: OFF'
    def press(self,k):
        if self.loading or self.over:return
        if k=='DEL':
            if len(self.letters)>1: self.letters.pop(); self.tiles[self.row][len(self.letters)].text=''
        elif k=='ENTER': self.submit()
        elif len(self.letters)<self.length:
            self.tiles[self.row][len(self.letters)].text=e.upper(k,self.tr); self.letters.append(k)
    def submit(self):
        g=''.join(self.letters)
        if len(g)!=self.length: self.msg.text='Not enough letters'; return
        if self.check and g!=self.answer and g not in e.VALID[self.lang][self.length] and g not in e.ANSWERS[self.lang][self.length]: self.msg.text='Not in the word list'; return
        for i,(ch,state) in enumerate(zip(g,e.evaluate(g,self.answer))):
            self.tiles[self.row][i].background_color=rgba(e.STATE_COLOR[state]); self.tiles[self.row][i].color=rgba(e.WHITE)
            if ch not in self.states or e.RANK[state]>e.RANK[self.states[ch]]: self.states[ch]=state
            if ch in self.keys:self.keys[ch].background_color=rgba(e.STATE_COLOR[self.states[ch]])
        if g==self.answer or self.row==5: self.finish(g==self.answer)
        else: self.row+=1; self.activate(); self.msg.text=f'Try {self.row+1} of 6'
    def hint(self):
        if self.loading or self.over or len(self.hints)>=2:return
        n=len(self.hints); a=self.answer; opts=[]
        if self.round.get('meaning'): opts.append('Meaning: '+e.re.sub(e.re.escape(a),'___',self.round['meaning'],flags=e.re.I))
        opts.extend([f'Ends with {e.upper(a[-1],self.tr)}.',f'Letter {(len(a)+1)//2+1} is {e.upper(a[(len(a)+1)//2],self.tr)}.'])
        self.hints.append(self.round.get(f'hint{n+1}') or opts[n]); self.hintlabel.text=' • '.join(self.hints); self.hintbtn.text=f'Hint ({2-len(self.hints)})'
    def showstats(self): self.statlabel.text='Played: {played}   Won: {won}   Streak: {streak}'.format(**self.stats)
    def finish(self,won):
        self.over=True; self.stats['played']+=1; self.stats['won']+=int(won); self.stats['streak']=self.stats['streak']+1 if won else 0; self.store.put('stats',**self.stats); self.showstats()
        self.msg.text='Solved!' if won else 'Out of tries'; content=BoxLayout(orientation='vertical',padding=dp(12),spacing=dp(8)); content.add_widget(self.label(e.upper(self.answer,self.tr)+'\n\n'+(self.round.get('meaning') or '')+'\n'+(self.round.get('fun_fact') or ''))); pop=Popup(title='Congratulations!' if won else 'Better luck next time',content=content,size_hint=(.92,.55)); content.add_widget(self.button('Play again',lambda:(pop.dismiss(),self.new()),e.ACCENT,size_hint_y=None,height=dp(44))); content.add_widget(self.button('Close',pop.dismiss,size_hint_y=None,height=dp(40))); pop.open()
    def settings(self):
        content=BoxLayout(orientation='vertical',padding=dp(10),spacing=dp(8)); content.add_widget(self.label('Optional Claude API key. Kept in memory only. Offline play needs no key.')); entry=TextInput(text=self.ai.key,password=True,multiline=False,size_hint_y=None,height=dp(44)); content.add_widget(entry); topic=Spinner(text=self.topic,values=e.TOPIC_CHOICES,size_hint_y=None,height=dp(44)); content.add_widget(topic); pop=Popup(title='Settings',content=content,size_hint=(.94,.55))
        def save(): self.ai.key=entry.text.strip(); self.topic=topic.text; pop.dismiss(); self.new()
        content.add_widget(self.button('Apply and start',save,e.ACCENT,size_hint_y=None,height=dp(44))); content.add_widget(self.button('Cancel',pop.dismiss,size_hint_y=None,height=dp(44))); pop.open()

if __name__=='__main__': WordAI().run()
