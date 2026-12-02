"""Deterministic recipe facts, proportional maths, and bounded kitchen guidance.
These replies are explicitly distinguished from model generations.
"""
import re,math
FRACTIONS={'½':.5,'¼':.25,'¾':.75,'⅓':1/3,'⅔':2/3,'⅛':.125,'⅜':.375,'⅝':.625,'⅞':.875}
NUM=r'(?:\d+\s*[½¼¾⅓⅔⅛⅜⅝⅞]|\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?|[½¼¾⅓⅔⅛⅜⅝⅞])'
MEASURE=re.compile(r'('+NUM+r')(?:\s*(to|–|-)\s*('+NUM+r'))?\s*(tablespoons?|teaspoons?|tbsp|tsp|cups?|grams?|g|kilograms?|kg|millilitres?|ml|litres?|liters?|l|cloves?|bunch(?:es)?|strands?|pinch(?:es)?|pieces?)(?![a-z])',re.I)
def number(value):
 value=re.sub(r'(\d)([½¼¾⅓⅔⅛⅜⅝⅞])',r'\1 \2',value.strip())
 return sum(FRACTIONS[x] if x in FRACTIONS else float(x.split('/')[0])/float(x.split('/')[1]) if '/' in x else float(x) for x in value.split())
def fmt(value):return str(int(value)) if value==int(value) else str(round(value,2))
def scale_line(text,factor):
 if factor==1:return text
 changed=False
 def measured(m):
  nonlocal changed
  changed=True
  return fmt(number(m[1])*factor)+('–'+fmt(number(m[3])*factor) if m[3] else '')+' '+m[4]
 result=MEASURE.sub(measured,text)
 if not changed:
  count=re.compile(r'('+NUM+r')(?:\s*(to|–|-)\s*('+NUM+r'))?\s*(medium|small|large)?$',re.I)
  def counted(m):
   if re.search(r'inch|\bcm\b|\bmm\b',text[max(0,m.start()-15):m.start()],re.I):return m[0]
   return fmt(number(m[1])*factor)+('–'+fmt(number(m[3])*factor) if m[3] else '')+(' '+m[4] if m[4] else '')
  result=count.sub(counted,result)
  if result==text:
   prefix=re.compile(r'^('+NUM+r')(?:\s*(to|–|-)\s*('+NUM+r'))?\s+',re.I)
   def prefixed(m):
    if re.match(r'(?:inch(?:es)?|cm|mm)\b',text[m.end():],re.I):return m[0]
    return fmt(number(m[1])*factor)+('–'+fmt(number(m[3])*factor) if m[3] else '')+' '
   result=prefix.sub(prefixed,text,count=1)
 return result

def named_recipe(message,selected,recipes,history=None):
 q=message.lower();names=[r for r in recipes if any(n.lower() in q for n in [r['name']]+r.get('aliases',[]))]
 if len(names)==1:return names[0]
 if not names and not re.search(r'(?:this|selected) recipe',q):
  for item in reversed(history or []):
   mentioned=[r for r in recipes if any(n.lower() in str(item.get('content','')).lower() for n in [r['name']]+r.get('aliases',[]))]
   if len(mentioned)==1:selected=mentioned[0];break
 # A different ingredient topic is general advice, unless this is an adaptation.
 if selected and not re.search(r'replace|substitut|instead|swap|jagah|vegan',q):
  ingredients=' '.join(selected['ingredients']).lower()
  for meat in ['chicken','mutton','fish','prawn','egg']:
   if re.search(r'\b'+meat+r's?\b',q) and not re.search(r'\b'+meat+r's?\b',ingredients):return None
 return selected

def hinglish(q):return bool(re.search(r'\b(kitna|kitni|kitne|chahiye|kaise|karu|karun|bahut|zyada|jyada|patli|patla|namak|bhi|nahi)\b',q))
def normalize_quantity_question(q,r):
 q=q.lower().strip().rstrip('?.! ')
 if r:
  q=re.sub(r'\s+(?:in|for)\s+(?:the\s+)?(?:'+'|'.join(re.escape(n.lower()) for n in [r['name']]+r.get('aliases',[]))+r')(?:\s+recipe)?$','',q)
  q=re.sub(r'\s+(?:is|are)$','',q)
 m=re.fullmatch(r'(.+?)\s+kitn[ai e]+(?:\s+chahiye)?',q)
 if m:q='how much '+m[1]
 return q

def factor_from_body(body):
 basis=body.get('serving_basis')
 if not isinstance(basis,dict):return 1
 a,b=basis.get('base'),basis.get('target')
 if all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and 1<=v<=100 for v in [a,b]):return b/a
 return 1

def quantity_answer(message,r,body):
 if not r:return None
 q=normalize_quantity_question(message,r)
 if factor_from_body(body)!=1:
  start=re.search(r'\b(?:how much|how many|quantity of|amount of)\b',q)
  if start:q=q[start.start():]
 m=re.fullmatch(r'(?:how much|how many|quantity of|amount of) (.+?)(?: (?:is |are )?(?:required|needed)| do i need| should i use| should i add)?',q)
 if not m:return None
 word=m[1].strip();aliases={'tomatoes':'tomato','potatoes':'potato','potatos':'potato','tomatos':'tomato','eggs':'egg','tamatar':'tomato','namak':'salt','pyaaz':'onion','adrak':'ginger','lehsun':'garlic'};word=aliases.get(word,word)
 if not re.fullmatch(r'[a-z]+(?: [a-z]+){0,3}',word) or re.search(r'\b(for|instead|replace|versus|without|enough|less|more|much|many|to|of)\b',word):return None
 terms={'tomato':['tomato','tomatoes'],'potato':['potato','potatoes'],'egg':['egg','eggs'],'cashew':['cashew','cashews','cashewnuts']}.get(word,[word])
 lines=[line for line in r['ingredients'] if any(re.search(r'\b'+re.escape(term)+r'\b',line,re.I) for term in terms)]
 if not lines:return None
 if word=='salt' and not any(re.search(r'\d|[¼½¾⅓⅔]',s) for s in lines):
  return 'Namak swad ke hisaab se thoda-thoda daalein; mix karke taste karein.' if hinglish(message.lower()) else 'Add salt to taste, a little at a time. Mix and taste before adding more.'
 if not any(re.search(r'\d|[¼½¾⅓⅔]',s) for s in lines):return f'The recipe lists {word} without a fixed amount.'
 return '\n'.join(dict.fromkeys(scale_line(s,factor_from_body(body)) for s in lines))

def recommendations(message,recipes,pantry):
 q=message.lower()
 if not re.search(r'what can i (?:cook|make)|which recipe|recommend|suggest.*(?:dish|meal|recipe)|kya (?:bana|pak)',q):return None
 terms=['rice','tamarind','curry leaves','paneer','tomato','onion','potato','chicken','mutton','fish','prawn','egg','spinach','fenugreek','okra','pumpkin','coconut','yogurt','chickpea','lentil','flour']
 selected=[t for t in terms if re.search(r'\b'+t+r'(?:es|s)?\b',q)]
 if not selected:selected=[str(t).lower() for t in pantry[:30]] if isinstance(pantry,list) else []
 if not selected:return None
 ranked=[]
 for r in recipes:
  ingredients=' '.join(r['ingredients']).lower();matched=[t for t in selected if re.search(r'\b'+re.escape(t)+r'(?:es|s)?\b',ingredients)]
  if matched:ranked.append((len(matched),r,matched))
 if not ranked:return 'No recipe in this collection lists those ingredients. Try one ingredient at a time in the recipe finder.'
 ranked.sort(key=lambda x:(-x[0],len(x[1]['ingredients'])))
 best=ranked[0][0];top=[x for x in ranked if x[0]==best][:3]
 return '\n'.join(x[1]['name']+' — matches '+', '.join(x[2])+'.' for x in top)

def guidance(message,r,history):
 q=message.lower();hi=hinglish(q)
 if r and r['id']==2076:
  butter_context='white butter' in q or any('white butter' in str(m.get('content','')).lower() for m in history[-6:])
  if butter_context and 'ghee' in q and re.search(r'how much|spread|topping|kitna',q):return 'For an optional topping, start with about ½ teaspoon of ghee on each hot, cooked paratha and add more to taste. This is a serving suggestion, not a measured amount in the source recipe.'
  if 'white butter' in q and re.search(r"don['’]?t have|do not have|no |without|out of|instead|substitut|replace|nahi",q):return 'Use a little regular butter or ghee on the hot, cooked paratha, or leave the topping off. If using salted butter, reduce any extra salt.'
 if re.search(r'yogurt|yoghurt|curd|dahi',q) and re.search(r'split|curdle|phat',q):return 'Yogurt splits when milk proteins coagulate and whey separates, especially under high heat or acidity. Heat it gently and stir in warm gravy gradually rather than adding cold yogurt to a boiling pan.'
 if re.search(r'spice|masala',q) and re.search(r'bitter|burnt|scorch',q):return 'Spices can turn bitter when scorched. If the base smells burnt, start that base again; next time use gentler heat and shorter frying.'
 if 'chicken' in q and re.search(r'marinat',q) and re.search(r'how long|kitni der|kitne ghante',q):return 'For many chicken recipes, 30 minutes to 2 hours in the refrigerator is a useful starting point; follow your recipe for longer or acidic marinades.'
 if re.search(r'what (?:does|is).*temper|why.*temper',q):return 'Tempering means briefly heating spices in oil or ghee to release their flavour and aroma into the fat.'
 if re.search(r'gravy|curry|sauce',q) and re.search(r'watery|too thin|patli|patla|paani zyada|pani zyada',q):
  return 'Gravy ko bina dhakkan ke halki aanch par pakao aur beech-beech mein hilao, taaki extra paani kam ho. Aur paani mat daalo; agar recipe mein cashew paste hai, thoda aur paste milakar paka sakte ho.' if hi else 'Simmer the gravy uncovered, stirring, to reduce excess liquid. If the recipe uses cashew paste, a little more can help; avoid adding more water.'
 if re.search(r'too salty|over.?salted|namak.*(?:zyada|jyada)|(?:zyada|jyada).*namak',q):
  return 'Bina namak wali gravy/base ya extra unsalted ingredients milao, phir taste karo. Sirf cheeni daalne se namak kam nahi hota.' if hi else 'Add more unsalted gravy/base or extra unsalted ingredients, then taste again. Sugar does not remove excess salt.'
 if 'garlic' in q and re.search(r'burn|scorch',q):return 'Cook garlic gently over low to medium-low heat and stir frequently; do not let it turn dark brown.'
 if re.search(r'replace|substitut|instead|jagah',q) and 'cream' in q and re.search(r'\bmilk\b',q):
  return 'Haan, unsweetened milk ko halki aanch par thoda-thoda add kar sakte ho; gravy cream jitni rich nahi hogi.' if hi else 'Yes—add unsweetened milk gradually over low heat. The gravy will be less rich than with cream.'
 if re.search(r'no milk|milk.*(?:nahi|na ho)|milk either',q) and any('cream' in str(m.get('content','')).lower() for m in history):return 'Use a little smooth cashew paste or unsweetened plant cream as an adaptation, or leave the cream out for a lighter gravy.'
 if 'naan' in q and re.search(r'soft|hard|naram',q):return 'Avoid overcooking the naan; brush it with garlic butter while hot and keep it covered with a clean tea towel until serving.'
 if r and 'vegan' in q and re.search(r'make|adapt|version|bana',q):
  lines=r['ingredients'];text=' '.join(lines).lower();swaps=[]
  for word,replacement in [('paneer','cubed firm tofu'),('butter','plant butter or oil'),('cream','unsweetened plant cream'),('ghee','oil'),('yogurt','unsweetened plant yogurt')]:
   if re.search(r'\b'+word+r'\b',text):swaps.append(replacement+' instead of '+word)
  if re.search(r'\bmilk\b',text) and not all(re.search(r'coconut|almond|soy|plant',s,re.I) for s in lines if re.search(r'\bmilk\b',s,re.I)):swaps.append('unsweetened plant milk instead of dairy milk')
  if swaps:return 'For a vegan adaptation, use '+', '.join(swaps)+'.'
 return None

def reference_reply(message,r,body,recipes,history):
 answer=quantity_answer(message,r,body)
 if answer:return answer,'recipe-data'
 answer=recommendations(message,recipes,body.get('pantry',[]))
 if answer:return answer,'recipe-data'
 answer=guidance(message,r,history)
 if answer:return answer,'kitchen-guidance'
 return None
