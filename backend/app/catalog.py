"""Small editable catalog. Quantities are raw/dry unless named ready-to-eat.
Recipes are practical meal examples, not nutritionally complete prescriptions.
"""
INGREDIENTS = {
    'oats': ('Rolled oats', 'g', ['oats', 'gluten'], 'pantry'),
    'milk': ('Milk', 'ml', ['milk'], 'fridge'),
    'yogurt': ('Plain yogurt', 'g', ['milk'], 'fridge'),
    'banana': ('Banana', 'count', [], 'counter'),
    'berries': ('Berries', 'g', [], 'fridge'),
    'egg': ('Eggs', 'count', ['egg'], 'fridge'),
    'spinach': ('Spinach', 'g', [], 'fridge'),
    'tomato': ('Tomato', 'g', [], 'fridge'),
    'rice': ('Dry rice', 'g', [], 'pantry'),
    'lentils': ('Dry lentils', 'g', ['lentil', 'legume'], 'pantry'),
    'chickpeas': ('Canned chickpeas, drained', 'g', ['chickpea', 'legume'], 'pantry'),
    'beans': ('Canned black beans, drained', 'g', ['bean', 'legume'], 'pantry'),
    'chicken': ('Raw chicken breast', 'g', ['chicken'], 'fridge'),
    'salmon': ('Raw salmon', 'g', ['fish'], 'fridge'),
    'tuna': ('Canned tuna, drained', 'g', ['fish'], 'pantry'),
    'tofu': ('Plain tofu', 'g', ['soy', 'legume'], 'fridge'),
    'vegetables': ('Plain carrots, peas, corn and green beans (no mushrooms)', 'g', [], 'freezer'),
    'broccoli': ('Broccoli', 'g', [], 'fridge'),
    'bread': ('Whole-wheat bread', 'count', ['wheat', 'gluten'], 'pantry'),
    'tortilla': ('Whole-wheat tortilla', 'count', ['wheat', 'gluten'], 'pantry'),
    'potato': ('Potato', 'g', [], 'pantry'),
    'cucumber': ('Cucumber', 'g', [], 'fridge'),
    'olive_oil': ('Olive oil', 'ml', [], 'pantry'),
    'quinoa': ('Dry quinoa', 'g', [], 'pantry'),
    'pasta': ('Dry whole-wheat pasta', 'g', ['wheat', 'gluten'], 'pantry'),
    'avocado': ('Avocado', 'count', [], 'counter'),
    'almonds': ('Plain almonds', 'count', ['tree nut'], 'pantry'),
    'brazil_nut': ('Plain Brazil nuts', 'count', ['tree nut'], 'pantry'),
    'egg_white': ('Egg whites (one egg white per count)', 'count', ['egg'], 'fridge'),
    'chapati': ('Plain vegetarian chapati, ready to heat', 'count', ['wheat','gluten'], 'fridge'),
    'quinoa_cup': ('Dry quinoa measured in cups', 'cup', [], 'pantry'),
    'onion': ('Onion', 'g', [], 'pantry'),
    'cumin': ('Plain ground cumin', 'g', [], 'pantry'),
    'turmeric': ('Plain ground turmeric', 'g', [], 'pantry'),
    'apple': ('Apple (sample fruit choice)', 'count', [], 'counter'),
    'protein_powder': ('Vegetarian protein powder (check product label)', 'scoop', ['milk','soy'], 'pantry'),
    'edamame_pack': ('Plain edamame snack pack (check label)', 'pack', ['soy','legume'], 'pantry'),
}

def recipe(id, name, slot, minutes, ingredients, steps, vegetarian=True):
    equipment={'overnight_oats':['fridge'],'yogurt_bowl':[],'avocado_toast':['toaster'],
               'chickpea_salad':[],'tuna_wrap':[],'salmon_broccoli':['oven'],
               'potato_beans':['microwave']}.get(id,['stove'])
    return dict(id=id, name=name, slot=slot, minutes=minutes, ingredients=ingredients,
                steps=steps, vegetarian=vegetarian, servings=1, equipment=equipment)

RECIPES = [
    recipe('egg_avocado_breakfast', 'Eggs, avocado toast & nuts', 'breakfast', 15, {'egg':2,'bread':1,'avocado':0.5,'almonds':5,'brazil_nut':1}, ['Use clean cookware and products checked for your restrictions.', 'Cook 2 eggs through; serve with one slice of toast and avocado.', 'Add almonds and Brazil nut. Half an avocado is a draft shopping portion; adjust to your actual amount.']),
    recipe('quinoa_chana', 'Quinoa, chickpea curry, egg white & fruit', 'lunch', 35, {'quinoa_cup':0.5,'chickpeas':120,'tomato':100,'onion':40,'olive_oil':5,'cumin':1,'turmeric':0.5,'egg_white':1,'apple':1}, ['Cook half a cup of dry quinoa following package instructions.', 'Cook onion, cumin and turmeric in fresh oil; add tomato and chickpeas, simmer until hot.', 'Serve with a fully cooked egg white and apple. Curry portions and apple are editable sample choices.']),
    recipe('quinoa_palak', 'Quinoa, spinach dal, egg white & fruit', 'lunch', 40, {'quinoa_cup':0.5,'lentils':60,'spinach':100,'tomato':80,'onion':40,'olive_oil':5,'cumin':1,'turmeric':0.5,'egg_white':1,'apple':1}, ['Cook quinoa according to package instructions.', 'Cook lentils fully; simmer with spinach, tomato, onion, spices and fresh oil.', 'Serve with a fully cooked egg white and apple. Curry portions and apple are editable sample choices.']),
    recipe('chapati_veg_curry', 'Two chapatis, vegetable curry & egg white', 'dinner', 30, {'chapati':2,'vegetables':180,'tomato':100,'onion':40,'olive_oil':5,'cumin':1,'turmeric':0.5,'egg_white':1}, ['Check chapati ingredients and vegetable mix; no mushrooms or meat-derived ingredients.', 'Cook onion and spices in fresh oil; add tomato and vegetables and cook through.', 'Heat 2 chapatis; serve with curry and one fully cooked egg white. Curry quantities are draft shopping portions.']),
    recipe('overnight_oats', 'Yogurt overnight oats', 'breakfast', 5, {'oats':40,'yogurt':150,'berries':75}, ['Mix oats and yogurt; refrigerate overnight.', 'Top with berries.']),
    recipe('banana_oats', 'Warm banana oats', 'breakfast', 10, {'oats':45,'milk':180,'banana':1}, ['Cook oats in milk.', 'Slice banana over the bowl.']),
    recipe('spinach_eggs', 'Spinach eggs on toast', 'breakfast', 10, {'egg':2,'spinach':50,'bread':1,'olive_oil':5}, ['Cook spinach in oil, add eggs and cook through.', 'Serve with toast.']),
    recipe('yogurt_bowl', 'Yogurt and fruit bowl', 'breakfast', 5, {'yogurt':200,'banana':1,'berries':75}, ['Add sliced banana and berries to yogurt.']),
    recipe('avocado_toast', 'Avocado tomato toast', 'breakfast', 5, {'bread':2,'avocado':0.5,'tomato':80}, ['Toast bread; add mashed avocado and tomato.']),
    recipe('tofu_scramble', 'Tofu vegetable scramble', 'breakfast', 15, {'tofu':150,'spinach':50,'tomato':80,'olive_oil':5}, ['Crumble tofu and cook with vegetables in oil until hot.']),
    recipe('chickpea_salad', 'Chickpea cucumber bowl', 'lunch', 10, {'chickpeas':160,'cucumber':100,'tomato':100,'olive_oil':5}, ['Rinse and drain chickpeas.', 'Chop vegetables and toss with oil.']),
    recipe('tuna_wrap', 'Tuna yogurt wrap', 'lunch', 10, {'tuna':100,'yogurt':40,'tortilla':1,'spinach':40}, ['Mix drained tuna with yogurt.', 'Fill tortilla with tuna and spinach.'], False),
    recipe('bean_toast', 'Warm black beans on toast', 'lunch', 10, {'beans':150,'bread':2,'tomato':100}, ['Heat drained beans with chopped tomato.', 'Serve on toast.']),
    recipe('lentil_soup', 'Lentil vegetable soup', 'lunch', 35, {'lentils':70,'vegetables':150,'tomato':100,'olive_oil':5}, ['Rinse lentils.', 'Simmer lentils and vegetables in water until fully cooked.']),
    recipe('chicken_salad', 'Chicken cucumber salad', 'lunch', 20, {'chicken':150,'cucumber':100,'tomato':100,'olive_oil':5}, ['Cook chicken thoroughly; cut into strips.', 'Serve with chopped vegetables.'], False),
    recipe('quinoa_beans', 'Quinoa black bean bowl', 'lunch', 25, {'quinoa':60,'beans':120,'tomato':100,'spinach':50}, ['Cook quinoa according to package instructions.', 'Heat beans and combine with quinoa and vegetables.']),
    recipe('chicken_rice', 'Chicken and vegetable rice', 'dinner', 30, {'chicken':150,'rice':60,'vegetables':150,'olive_oil':5}, ['Cook rice according to package instructions.', 'Cook chicken thoroughly with vegetables and oil.', 'Serve together.'], False),
    recipe('salmon_broccoli', 'Salmon with broccoli and potato', 'dinner', 30, {'salmon':150,'broccoli':180,'potato':150,'olive_oil':5}, ['Roast potato and broccoli with oil.', 'Add salmon and cook thoroughly.'], False),
    recipe('tofu_rice', 'Tofu vegetable rice bowl', 'dinner', 25, {'tofu':180,'rice':60,'vegetables':150,'olive_oil':5}, ['Cook rice.', 'Pan-cook tofu and vegetables until hot.', 'Serve together.']),
    recipe('lentil_rice', 'Lentils with rice and spinach', 'dinner', 35, {'lentils':70,'rice':50,'spinach':100,'olive_oil':5}, ['Cook lentils and rice separately until done.', 'Stir spinach into lentils until wilted.']),
    recipe('quick_bean_bowl', 'Quick warm bean bowl', 'dinner', 10, {'beans':180,'tomato':100,'spinach':60,'avocado':0.5}, ['Heat drained beans with tomato and spinach.', 'Top with avocado.']),
    recipe('vegetable_omelet', 'Vegetable omelet', 'dinner', 10, {'egg':2,'spinach':60,'tomato':100,'olive_oil':5}, ['Cook vegetables in oil.', 'Add beaten eggs and cook through.']),
    recipe('chickpea_pasta', 'Chickpea tomato pasta', 'dinner', 20, {'pasta':70,'chickpeas':100,'tomato':150,'olive_oil':5}, ['Boil pasta according to its package.', 'Cook tomato and chickpeas in oil; combine.']),
    recipe('potato_beans', 'Microwave potato with beans', 'dinner', 15, {'potato':200,'beans':150,'yogurt':40}, ['Pierce and microwave potato until cooked.', 'Heat beans; add to potato with yogurt.']),
]
BY_ID = {r['id']:r for r in RECIPES}
STORES = ['Walmart Neighborhood Market', 'Walmart Supercenter', "Sam’s Club"]
ALIASES = {'dairy':'milk','eggs':'egg','peanuts':'peanut','nuts':'tree nut','tree nuts':'tree nut','soya':'soy','soybeans':'soy','shellfish':'shellfish','sesame seeds':'sesame','wheat allergy':'wheat','gluten intolerance':'gluten','fish':'fish'}
ALIASES.update({'mushrooms':'mushroom'})
KNOWN_ALLERGENS = {'mushroom','milk','egg','peanut','tree nut','soy','wheat','gluten','fish','shellfish','sesame','oats','lentil','legume','chickpea','bean','chicken'}

def ingredient_list():
    return [dict(id=k, name=v[0], unit=v[1], allergens=v[2], location=v[3]) for k,v in INGREDIENTS.items()]
