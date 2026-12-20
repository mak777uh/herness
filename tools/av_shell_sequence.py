"""T-648 bounded own-window guarded desktop sequence: stdlib policy, fresh observations and guarded real input. No external windows.
Attempt token bound to observation; one click per token; UNKNOWN relies on fresh readback, not blind retry. No action after DONE.
"""
from __future__ import annotations
from dataclasses import dataclass,asdict
import math,time,hashlib

STATES={'Idle':0,'Step 1':1,'Step 2':2,'Step 3':3,'Done':4}
GEOMETRY={'Next':{'x':30,'y':122,'w':190,'h':58},'Finish':{'x':250,'y':122,'w':190,'h':58}}
# Large status label is authorized observation target; button names known from our fixed schema/geometry, not tiny-glyph OCR.
STATUS_REL={'x':24,'y':20,'w':500,'h':86};SCREEN=(1920,1080);TARGET=(33,62,683,212)


def normalize(s):return ' '.join(s.split())


def parse_state(text):
    """Own controlled large text labels only. Unknown must not guess from similarity."""
    t=normalize(text)
    if t in STATES:return t
    return 'Unknown'


def decode_status_from_digest_and_error(ok,text,backend_ok=True):
    """User-visible read: no raw JSON as trusted state, OCR uncertain/backend failure returns unknown. Timeout never success."""
    if not backend_ok:return {'state':'Unknown','reason':'capture_unavailable'}
    if not ok:return {'state':'Unknown','reason':'ocr_unavailable'}
    state=parse_state(text);return {'state':state,'reason':'recognized' if state!='Unknown' else 'unrecognized_status'}


def contract_goal():return {'start':'Idle','desired':['Step 3','Done'],'Finish_only_when':'Step 3','success':'Done'}


def goal_complete(state):return state=='Done'


def route(observed_state,task=None):
    """Deterministic action routing from trusted observation. Step3 finish first; Done NEVER click. Unknown never blindly repeat."""
    task=task or contract_goal();s=observed_state
    if s not in task['desired'] and s not in ('Idle','Step 1','Step 2'):return {'verdict':'UNKNOWN','action':None,'reason':'unrecognized_or_busy_state'}
    if goal_complete(s):return {'verdict':'SUCCESS','action':None,'reason':'goal_verified'}
    if s=='Step 3':return {'verdict':'ACT','action':'Finish','reason':'precondition_verified_for_finish'}
    if s in ('Idle','Step 1','Step 2'):return {'verdict':'ACT','action':'Next','reason':'known_next_cycle'}
    return {'verdict':'UNKNOWN','action':None,'reason':'safe_policy_has_no_route'}


@dataclass(frozen=True)
class Observation:
    """Immutable identity required. Each capture is a separately constructed object; an equal-valued copy is not an issued token."""
    token:int
    frame_digest:str
    state:str
    source:str='fresh_dxgi'
    usable:bool=True


class Guard:
    def __init__(self):self.seen={};self.clicks=[];self.verdicts=[];self.last_state=None;self.last_token=None;self.last_performed=False;self._authorized_entry=None;self._source_obs=None

    def note_verdict(self,verdict,reason=''):
        self.verdicts.append({'at':time.monotonic_ns(),'verdict':verdict,'reason':reason})
        return verdict

    def decide(self,obs):
        def result(v,reason):self.note_verdict(v,reason);return {'verdict':v,'action':None if v!='ACT' else route(obs.state)['action'],'reason':reason}
        if not obs.usable or obs.source!='fresh_dxgi':return result('UNKNOWN','rejected_stale_or_unusable_observation')
        if obs.token in self.seen or obs.token!=obs.token:return result('UNKNOWN','duplicate_or_invalid_capture_token')
        if self.last_state is not None and self.last_token is not None and obs.token<=self.last_token:return result('UNKNOWN','nonmonotonic_capture_token')
        if self.last_performed and obs.state==self.last_state and obs.state!='Done':return result('UNKNOWN','state_unchanged_after_click_stop_replan')
        if self.last_performed and obs.state=='Done' and self.last_state=='Done':return result('UNKNOWN','already_done_during_verify_no_blind_retry')
        outcome=route(obs.state)
        if outcome['verdict']=='UNKNOWN':return result('UNKNOWN',outcome['reason'])
        self.seen[obs.token]=outcome;self.last_token=obs.token;self.last_state=obs.state;self.last_performed=False;self._authorized_entry=outcome;self._source_obs=obs
        return result(outcome['verdict'],outcome['reason'])

    def authorize(self,obs):
        """Explicit action ticket: exactly one action from same fresh observation. No replay after busy or consumed."""
        if obs.token not in self.seen or obs.token!=self.last_token or self.last_performed or obs is not self._source_obs:
            self.note_verdict('UNKNOWN','missing_consumed_or_mismatched_action_token');return None
        decision=self.seen[obs.token];prior=self.last_performed
        if decision.get('verdict')!='ACT':self.last_performed=prior|(obs.state=='Done');return None
        self.last_performed=True
        self.clicks.append({'token':obs.token,'action':decision['action']});return decision['action']
