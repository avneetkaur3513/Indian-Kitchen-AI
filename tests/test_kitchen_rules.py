import json,unittest
from pathlib import Path
import kitchen_rules as k
RECIPES=json.loads((Path(__file__).parents[1]/'data/recipes.json').read_text());BY_ID={r['id']:r for r in RECIPES}
class Grounding(unittest.TestCase):
 def test_counts_ranges_fractions_and_dimensions(self):
  cases=[('4 skinless chicken breasts, cut into pieces',2,'8 skinless chicken breasts, cut into pieces'),('200 to 250 grams Paneer',1.5,'300–375 grams Paneer'),('1½ tsp salt',2,'3 tsp salt'),('1 inch ginger',2,'1 inch ginger'),('2 medium onions',2,'4 medium onions')]
  for original,factor,expected in cases:
   with self.subTest(original=original):self.assertEqual(k.scale_line(original,factor),expected)
 def test_dal_makhni_alias_selects_new_recipe(self):
  r=k.named_recipe('How much rajma for Dal Makhni?',BY_ID[2058],RECIPES);self.assertEqual(r['id'],498);self.assertEqual(r['name'],'Dal Makhani');self.assertIn('40 g rajma',k.quantity_answer('How much rajma for Dal Makhni?',r,{}))
 def test_white_butter_paratha_substitution(self):
  text=k.guidance('i dont have white butter',BY_ID[2076],[]);self.assertIn('ghee',text);self.assertIn('cooked paratha',text);self.assertNotIn('cream cheese',text)
 def test_paratha_ghee_followup_is_a_serving_suggestion(self):
  text=k.guidance('Can I use ghee instead, and how much should I spread on each paratha?',BY_ID[2076],[{'role':'user','content':'I do not have white butter'}]);self.assertIn('½ teaspoon',text);self.assertIn('cooked paratha',text);self.assertIn('serving suggestion',text)
 def test_common_potato_spelling(self):self.assertIn('3 to 4 medium potatoes',k.quantity_answer('how many potatos are required?',BY_ID[2076],{}))
 def test_hinglish_source_quantity(self):self.assertIn('200 to 250',k.quantity_answer('Paneer kitna chahiye?',BY_ID[2058],{}))
 def test_named_recipe_quantity_not_invented(self):
  r=k.named_recipe('How much chicken is in Butter Chicken?',BY_ID[2058],RECIPES);self.assertEqual(r['id'],9001);self.assertIn('4 skinless chicken',k.quantity_answer('How much chicken is in Butter Chicken?',r,{}))
 def test_explicit_serving_math_preserves_range(self):
  text=k.quantity_answer('Using my original yield of 4 and target of 6, how much paneer should I use?',BY_ID[2058],{'serving_basis':{'base':4,'target':6}});self.assertIn('300–375',text)
 def test_general_chicken_question_drops_paneer_context(self):self.assertIsNone(k.named_recipe('How long should I marinate chicken?',BY_ID[2058],RECIPES))
 def test_followup_uses_last_named_dish(self):
  r=k.named_recipe('How much garlic?',BY_ID[2058],RECIPES,[{'role':'user','content':'I am making Butter Chicken.'}]);self.assertEqual(r['id'],9001)
 def test_recommendations_have_actual_matching_ingredients(self):
  text=k.recommendations('I have rice, tamarind and curry leaves. Which recipe can I make?',RECIPES,[]);self.assertIn('Imli Chawal',text);self.assertNotIn('Nadru Palak',text)
 def test_vegan_adaptation_addresses_all_dairy(self):
  text=k.guidance('How can I make this vegan?',BY_ID[2058],[])
  for term in ['paneer','cream','butter']:self.assertIn(term,text)
 def test_hindi_watery_gravy_does_not_add_water(self):self.assertIn('Aur paani mat daalo',k.guidance('Gravy bahut patli hai, kya karun?',BY_ID[2058],[]))
 def test_chicken_marination_mentions_refrigerator(self):self.assertIn('refrigerator',k.guidance('How long should I marinate chicken?',None,[]))
 def test_yogurt_explanation_does_not_invent_culture_separation(self):
  text=k.guidance('Explain why yogurt splits when heated.',BY_ID[504],[]);self.assertIn('proteins',text);self.assertIn('whey',text)
 def test_burnt_spice_advice_does_not_mask_with_sugar(self):
  text=k.guidance('Why does my spice mix taste bitter after frying?',BY_ID[9001],[]);self.assertIn('start that base again',text);self.assertNotIn('sugar',text)
 def test_bounded_rules_do_not_swallow_other_questions(self):self.assertIsNone(k.reference_reply('What does cumin taste like?',BY_ID[2058],{},RECIPES,[]))
if __name__=='__main__':unittest.main()
