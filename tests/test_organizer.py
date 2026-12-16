import json
import pytest
from holzcnc.organizer import Organizer, translate, validate


def test_group_translation_and_validation():
    line={'id':'line','kind':'line','name':'Linie','offset':[0.,0.,0.],'points':[[0,0,0],[10,0,0]]}
    group={'id':'group','kind':'group','name':'Gruppe','children':[line]}
    validate([group]); translate(group,5,-2,3)
    assert line['offset']==[5,-2,3]
    validate(json.loads(json.dumps([group])))
    with pytest.raises(ValueError): validate([group,line])


def test_organizer_selection_and_edit():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    w=Organizer()
    line={'id':'line','kind':'line','name':'Linie','offset':[0.,0.,0.],'points':[[0,0,0],[10,0,0]]}
    group={'id':'group','kind':'group','name':'Gruppe','children':[line]}
    w.nodes=[group]; w.refresh('line')
    assert w.selected() is line
    w.select_id('group'); w.tree.currentItem().setText(1, '12.5')
    assert line['offset'][0]==12.5
    assert group['offset'][0]==12.5
    w.select_id('group'); translate(w.selected(),1,2,3)
    assert line['offset']==[13.5,2,3]
    assert group['offset']==[13.5,2,3]
    w.move_to(line,None)
    assert line['offset']==[13.5,2,3] and line in w.nodes
    w.close()
