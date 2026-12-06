from copy import deepcopy
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
from uuid import uuid4
from .catalog import INGREDIENTS, RECIPES, BY_ID, STORES, ALIASES, KNOWN_ALLERGENS
from .schemas import Profile, PantryInput, PurchaseInput, PlanInput, ReplaceInput, MealInput, EatInput, StoreInput, AisleInput, PrepInput

def today():
    return datetime.now(ZoneInfo('America/Chicago')).date()

def fresh_state():
    return dict(profile=Profile().model_dump(), pantry={}, plan=[], shopping=[], prep=[], logs=[], store_preferences={}, aisles=[])

def known_ingredient(id):
    if id not in INGREDIENTS:
        raise ValueError('Unknown ingredient. Choose one from the ingredient catalog.')

def restrictions(profile):
    labels = [x.strip().lower() for x in profile['allergies'] + profile['intolerances'] if x.strip()]
    normalized = {ALIASES.get(x,x) for x in labels}
    unknown = normalized - KNOWN_ALLERGENS - set(INGREDIENTS)
    if unknown:
        raise ValueError('Cannot verify these restrictions against the recipe catalog: ' + ', '.join(sorted(unknown)) + '. Add catalog coverage before planning.')
    return normalized

def compatible(r, profile):
    blocked = restrictions(profile)
    if profile['vegetarian'] and not r['vegetarian']:
        return False
    if profile['equipment'].strip():
        supplied=profile['equipment'].lower().replace('stovetop','stove').replace('hob','stove')
        if any(e not in supplied for e in r['equipment']):
            return False
    for id in r['ingredients']:
        name, _, allergens, _ = INGREDIENTS[id]
        if blocked.intersection(set(allergens) | {id}):
            return False
        if any(a.lower().strip() and (a.lower().strip() in name.lower() or a.lower().strip() == id) for a in profile['avoid']):
            return False
    return True

def assert_plannable(s):
    p = s['profile']
    if not p['confirmed']:
        raise ValueError('Save your profile and confirm your food restrictions first.')
    restrictions(p)
    if p['clinician_constraints'].strip():
        raise ValueError('This prototype cannot validate clinician-specific constraints. Keep them recorded and use manual planning with your clinician; automatic meal planning is disabled.')

def choose(s, slot, used, minutes=None, missing=None, preferred=None):
    candidates = [r for r in RECIPES if r['slot'] == slot and compatible(r,s['profile']) and r['minutes'] <= (minutes or s['profile']['cooking_minutes']) and (not missing or missing not in r['ingredients'])]
    if preferred:
        candidates = [r for r in candidates if r['id'] == preferred]
    if not candidates:
        raise ValueError(f'No verified {slot} recipe matches these constraints. Try more cooking time or add recipes; restrictions will not be relaxed.')
    def score(r):
        pantry = sum(s['pantry'].get(i,0) > 0 for i in r['ingredients'])
        liked = sum(any(l.lower() in INGREDIENTS[i][0].lower() for i in r['ingredients']) for l in s['profile']['likes'] if l)
        return (r['id'] not in used, liked, pantry, -r['minutes'])
    return max(candidates,key=score)

def recompute(s):
    required = {}
    prep = []
    days=len({m['date'] for m in s['plan'] if not m['eaten']})
    for id,qty in s['profile'].get('daily_supplies',{}).items():
        a=PantryInput(ingredient_id=id,quantity=qty)
        known_ingredient(id)
        if not compatible(dict(ingredients={id:a.quantity},vegetarian=id not in {'chicken','salmon','tuna'},equipment=[]),s['profile']):
            raise ValueError('A daily supply conflicts with your food restrictions: '+id)
        required[id]=a.quantity*days
    for meal in s['plan']:
        if meal['cooked'] or meal['eaten']:
            continue
        r = BY_ID[meal['recipe_id']]
        for id, amount in r['ingredients'].items():
            required[id] = required.get(id,0) + amount * meal['servings']
        notes=s['profile'].get('preparation_notes','')
        steps=([notes] if notes else []) + r['steps']
        prep.append(dict(meal_id=meal['id'], date=meal['date'], title=f"Prepare {r['name']}", steps=steps, done=meal.get('prep_done',False)))
    shopping=[]
    for id, qty in sorted(required.items()):
        stock=s['pantry'].get(id,0)
        store=s['store_preferences'].get(id,STORES[0])
        branch=s['profile']['stores'].get(store,'')
        aisle=next((a for a in s['aisles'] if a['ingredient_id']==id and a['store']==store and a['branch']==branch),None)
        shopping.append(dict(ingredient_id=id,name=INGREDIENTS[id][0],unit=INGREDIENTS[id][1],required=round(qty,3),at_home=round(stock,3),buy=round(max(0,qty-stock),3),store=store,branch=branch,aisle=aisle))
    s['shopping']=shopping
    s['prep']=prep

def get_meal(s,id):
    meal=next((m for m in s['plan'] if m['id']==id),None)
    if not meal:
        raise ValueError('Meal not found. Refresh your plan.')
    return meal

def apply(state, operation, args):
    s=deepcopy(state)
    if operation=='profile':
        p=Profile.model_validate(args).model_dump()
        # Saving a stricter profile invalidates unprepared meals instead of leaving unsafe plans active.
        s['profile']=p
        s['plan']=[m for m in s['plan'] if m['cooked'] or m['eaten']]
        title='Profile saved; unprepared meals cleared. Generate a fresh plan.'
    elif operation in ('pantry','purchase'):
        a=(PurchaseInput if operation=='purchase' else PantryInput).model_validate(args)
        known_ingredient(a.ingredient_id)
        s['pantry'][a.ingredient_id]=round(a.quantity+(s['pantry'].get(a.ingredient_id,0) if operation=='purchase' else 0),3)
        title=f"{'Purchase recorded' if operation=='purchase' else 'Pantry corrected'}: {INGREDIENTS[a.ingredient_id][0]}"
    elif operation=='plan':
        assert_plannable(s)
        a=PlanInput.model_validate(args)
        start=date.fromisoformat(a.start_date) if a.start_date else today()
        if a.recipe_ids and len(a.recipe_ids)!=a.days*3:
            raise ValueError('Provide exactly one recipe per meal, or omit recipe_ids.')
        used=[]
        new=[]
        for d in range(a.days):
            for slot in ['breakfast','lunch','dinner']:
                pref=a.recipe_ids[len(new)] if a.recipe_ids else s['profile'].get('preferred_meals',{}).get(slot)
                r=choose(s,slot,used,preferred=pref)
                used.append(r['id'])
                new.append(dict(id=str(uuid4()),date=str(start+timedelta(days=d)),slot=slot,recipe_id=r['id'],servings=s['profile']['household_size'],cooked=False,eaten=False,prep_done=False))
        s['plan']=[m for m in s['plan'] if m['cooked'] and not m['eaten']] + new
        title=f'{a.days}-day plan saved with shopping list and preparation tasks'
    elif operation=='replace':
        assert_plannable(s)
        a=ReplaceInput.model_validate(args)
        m=get_meal(s,a.meal_id)
        if m['cooked'] or m['eaten']:
            raise ValueError('A cooked or eaten meal cannot be replaced.')
        if a.missing_ingredient:
            known_ingredient(a.missing_ingredient)
            s['pantry'][a.missing_ingredient]=0
        r=choose(s,m['slot'],[m['recipe_id']],a.max_minutes,a.missing_ingredient,a.recipe_id)
        m.update(recipe_id=r['id'],prep_done=False)
        title=f"Meal changed to {r['name']}; shopping and preparation updated"
    elif operation=='cook':
        a=MealInput.model_validate(args)
        m=get_meal(s,a.meal_id)
        if m['cooked'] or m['eaten']:
            raise ValueError('This meal is already cooked or eaten.')
        r=BY_ID[m['recipe_id']]
        if not compatible(r,s['profile']):
            raise ValueError('This meal conflicts with your current restrictions.')
        shortage=[INGREDIENTS[i][0] for i,q in r['ingredients'].items() if s['pantry'].get(i,0)<q*m['servings']]
        if shortage:
            raise ValueError('Confirm pantry quantities or purchases first. Missing: '+', '.join(shortage))
        for i,q in r['ingredients'].items():
            s['pantry'][i]=round(s['pantry'][i]-q*m['servings'],3)
        m['cooked']=True
        title='Meal cooked; ingredients deducted once'
    elif operation=='eat':
        a=EatInput.model_validate(args)
        if a.meal_id:
            m=get_meal(s,a.meal_id)
            if not m['cooked']:
                raise ValueError('Mark this meal cooked first, or log a separate meal description.')
            if m['eaten']:
                raise ValueError('This meal is already logged.')
            m['eaten']=True
            description=BY_ID[m['recipe_id']]['name']
        else:
            if not a.description.strip():
                raise ValueError('Describe the meal you ate.')
            description=a.description
        s['logs'].append(dict(date=str(today()),description=description))
        title='Meal logged; pantry unchanged'
    elif operation=='store':
        a=StoreInput.model_validate(args)
        if a.store not in STORES:
            raise ValueError('Choose a supported store.')
        ids=[a.ingredient_id] if a.ingredient_id else list(INGREDIENTS)
        for i in ids:
            known_ingredient(i)
            s['store_preferences'][i]=a.store
        title=f'Shopping assigned to {a.store}; availability remains unverified'
    elif operation=='aisle':
        a=AisleInput.model_validate(args)
        known_ingredient(a.ingredient_id)
        if a.store not in STORES or not s['profile']['stores'].get(a.store):
            raise ValueError('Save the exact store address or number in your profile first.')
        if date.fromisoformat(a.checked_on)>today():
            raise ValueError('Verification date cannot be in the future.')
        record=a.model_dump() | {'branch':s['profile']['stores'][a.store]}
        s['aisles']=[v for v in s['aisles'] if (v['ingredient_id'],v['store'],v['branch'])!=(a.ingredient_id,a.store,record['branch'])]+[record]
        title='Product aisle saved with store and verification details'
    elif operation=='prep':
        a=PrepInput.model_validate(args)
        get_meal(s,a.meal_id)['prep_done']=a.done
        title='Preparation checklist updated'
    else:
        raise ValueError('Unsupported action')
    recompute(s)
    return s,title
