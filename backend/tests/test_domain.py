from copy import deepcopy
import pytest
from app.domain import fresh_state, apply, compatible
from app.catalog import BY_ID, STORES

def ready():
    s=fresh_state();s['profile']['confirmed']=True;return s

def test_vegetarian_mushroom_restriction_and_recurring_meals():
    s=ready()
    s['profile'].update(vegetarian=True, allergies=['mushrooms'], cooking_minutes=45,
        preparation_notes='No meat or oil previously used for meat.',
        preferred_meals={'breakfast':'egg_avocado_breakfast','dinner':'chapati_veg_curry'})
    new,_=apply(s,'plan',{'days':3})
    assert all(BY_ID[m['recipe_id']]['vegetarian'] for m in new['plan'])
    assert {m['recipe_id'] for m in new['plan'] if m['slot']=='breakfast'}=={'egg_avocado_breakfast'}
    assert all(p['steps'][0]=='No meat or oil previously used for meat.' for p in new['prep'])
    assert not compatible(BY_ID['chicken_rice'],s['profile'])
    with pytest.raises(ValueError):
        apply(s,'plan',{'days':1,'recipe_ids':['egg_avocado_breakfast','chicken_salad','chapati_veg_curry']})

def test_daily_supplies_count_days_and_check_restrictions():
    s=ready();s['profile']['daily_supplies']={'edamame_pack':1}
    s['pantry']['edamame_pack']=1
    new,_=apply(s,'plan',{'days':3})
    item=next(x for x in new['shopping'] if x['ingredient_id']=='edamame_pack')
    assert (item['required'],item['at_home'],item['buy'])==(3,1,2)
    s['profile']['allergies']=['soy']
    with pytest.raises(ValueError,match='daily supply conflicts'):
        apply(s,'plan',{'days':1})

def test_mushrooms_rejected_when_ingredient_is_tagged(monkeypatch):
    from app.catalog import INGREDIENTS
    monkeypatch.setitem(INGREDIENTS,'mushroom',('Mushroom','g',['mushroom'],'fridge'))
    p=ready()['profile'];p['allergies']=['mushrooms']
    assert not compatible(dict(ingredients={'mushroom':100},vegetarian=True,equipment=[]),p)

def plan(s=None):
    return apply(s or ready(),'plan',{'days':1,'recipe_ids':['spinach_eggs','chickpea_salad','vegetable_omelet']})[0]

def test_partial_stock_combines_recipes_and_does_not_consume():
    s=ready();s['pantry']['egg']=3
    new=plan(s)
    eggs=next(x for x in new['shopping'] if x['ingredient_id']=='egg')
    assert (eggs['required'],eggs['at_home'],eggs['buy'])==(4,3,1)
    assert new['pantry']==s['pantry']

def test_replacement_recomputes_dependencies_and_preserves_other_meals():
    s=plan();dinner=s['plan'][2]
    new,_=apply(s,'replace',{'meal_id':dinner['id'],'recipe_id':'quick_bean_bowl'})
    assert new['plan'][:2]==s['plan'][:2]
    assert next(x for x in new['shopping'] if x['ingredient_id']=='egg')['required']==2
    assert any('Quick warm bean bowl' in x['title'] for x in new['prep'])

def test_allergen_alias_and_unknown_restriction():
    s=ready();s['profile']['allergies']=['dairy']
    assert not compatible(BY_ID['yogurt_bowl'],s['profile'])
    s['profile']['allergies']=['mystery spice']
    with pytest.raises(ValueError,match='Cannot verify'):plan(s)

def test_no_silent_restriction_relaxation():
    s=ready();s['profile']['allergies']=['egg']
    with pytest.raises(ValueError,match='No verified'):plan(s)

def test_cook_then_eat_deducts_once():
    s=plan();meal=s['plan'][0]
    s['pantry']={i:q for i,q in BY_ID[meal['recipe_id']]['ingredients'].items()}
    cooked,_=apply(s,'cook',{'meal_id':meal['id']})
    eaten,_=apply(cooked,'eat',{'meal_id':meal['id']})
    assert cooked['pantry']==eaten['pantry']
    assert all(q==0 for q in eaten['pantry'].values())
    with pytest.raises(ValueError):apply(eaten,'cook',{'meal_id':meal['id']})

def test_restaurant_log_does_not_change_pantry():
    s=ready();s['pantry']['egg']=8
    logged,_=apply(s,'eat',{'description':'Lunch outside'})
    assert logged['pantry']==s['pantry']

def test_failed_cook_does_not_partially_mutate_input():
    s=plan();original=deepcopy(s)
    with pytest.raises(ValueError,match='Missing'):apply(s,'cook',{'meal_id':s['plan'][0]['id']})
    assert s==original

def test_purchase_uses_package_quantity():
    s=ready();s['pantry']['egg']=8
    new,_=apply(s,'purchase',{'ingredient_id':'egg','quantity':12})
    assert new['pantry']['egg']==20

def test_store_change_does_not_invent_aisles_or_change_quantities():
    s=plan();new,_=apply(s,'store',{'store':STORES[2]})
    assert [x['buy'] for x in s['shopping']]==[x['buy'] for x in new['shopping']]
    assert all(x['store']==STORES[2] and x['aisle'] is None for x in new['shopping'])

def test_profile_change_invalidates_unprepared_plan():
    s=plan();p=s['profile']|{'allergies':['egg']}
    new,_=apply(s,'profile',p)
    assert not new['plan'] and not new['shopping']

def test_aisle_requires_exact_branch():
    s=plan()
    with pytest.raises(ValueError,match='exact store'):apply(s,'aisle',{'ingredient_id':'egg','store':STORES[0],'product':'Example eggs','aisle':'A2','source':'App','checked_on':'2026-12-01'})

def test_invalid_quantities_and_unconfirmed_profile():
    with pytest.raises(ValueError):apply(ready(),'pantry',{'ingredient_id':'egg','quantity':-1})
    with pytest.raises(ValueError,match='confirm'):apply(fresh_state(),'plan',{})

def test_clinical_constraints_block_automatic_plan():
    s=ready();s['profile']['clinician_constraints']='Low potassium'
    with pytest.raises(ValueError,match='clinician'):plan(s)

def test_equipment_constraints_are_enforced():
    s=ready();s['profile']['equipment']='microwave'
    assert not compatible(BY_ID['salmon_broccoli'],s['profile'])
    assert compatible(BY_ID['potato_beans'],s['profile'])
