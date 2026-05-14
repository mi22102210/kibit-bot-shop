from aiogram.fsm.state import State, StatesGroup


class OrderFSM(StatesGroup):
    waiting_name = State()
    waiting_phone = State()
    waiting_address = State()
    confirming = State()


class ConsultantFSM(StatesGroup):
    waiting_category = State()
    waiting_budget = State()


class ProfileFSM(StatesGroup):
    editing_field = State()