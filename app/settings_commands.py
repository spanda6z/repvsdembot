from html import escape
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from app.config import settings
from app.storage import add_filter, get_filter, list_filters, remove_filter, get_setting, set_setting

router = Router()

def admin(message: Message) -> bool:
    return bool(message.from_user and message.from_user.id in settings.admin_ids)

def enabled(key: str, default: str = '1') -> bool:
    return get_setting(key, default) == '1'

@router.message(Command('alert'))
async def alert(message: Message) -> None:
    if not admin(message): return
    parts = (message.text or '').split()
    action = parts[1].lower() if len(parts) > 1 else 'settings'
    if action == 'settings':
        await message.answer('<b>Buy alert settings</b>\nMinimum buy: $' + get_setting('alert_min_usd','0') + ' USD\nImage: ' + ('ON' if enabled('alert_image') else 'OFF') + '\nEmoji: ' + get_setting('alert_emoji','both') + '\n\n/alert min 25\n/alert image on|off\n/alert emoji rep|dem|both|none\n/alert test\n\n<i>USD threshold is saved but not enforced yet: current transaction decoder does not calculate USD buy value.</i>')
    elif action == 'min' and len(parts) == 3:
        try:
            value = float(parts[2]); assert 0 <= value <= 1000000000
        except (ValueError, AssertionError):
            await message.reply('Enter a valid USD amount, e.g. /alert min 25'); return
        set_setting('alert_min_usd', str(value)); await message.answer('Saved minimum buy amount: $' + str(value) + ' USD. USD filtering is pending buy-value decoding.')
    elif action == 'image' and len(parts) == 3 and parts[2].lower() in {'on','off'}:
        set_setting('alert_image', '1' if parts[2].lower() == 'on' else '0'); await message.answer('Alert image ' + parts[2].upper() + '.')
    elif action == 'emoji' and len(parts) == 3 and parts[2].lower() in {'rep','dem','both','none'}:
        set_setting('alert_emoji', parts[2].lower()); await message.answer('Alert emoji set to ' + parts[2].lower() + '.')
    elif action == 'test':
        await message.answer('🧪 <b>REP BUY — TEST ALERT</b>\nAmount: 1,000,000 REP\nBuyer: <code>ExampleWallet</code>\n<i>Test only; not a real transaction.</i>')
    else: await message.reply('Use /alert settings to view controls.')

@router.message(Command('group'))
async def group(message: Message) -> None:
    if not admin(message): return
    parts = (message.text or '').split()
    if len(parts) == 1 or (len(parts) > 1 and parts[1].lower() == 'settings'):
        await message.answer('<b>Group settings</b>\nModeration: ' + ('ON' if enabled('group_moderation') else 'OFF') + '\nVerification: ' + ('ON' if enabled('group_verification') else 'OFF') + '\n\n/group moderation on|off\n/group verification on|off')
        return
    if len(parts) != 3 or parts[2].lower() not in {'on','off'}: await message.reply('Use /group moderation on|off or /group verification on|off'); return
    key = {'moderation':'group_moderation','verification':'group_verification'}.get(parts[1].lower())
    if not key: await message.reply('Choose moderation or verification.'); return
    set_setting(key, '1' if parts[2].lower() == 'on' else '0'); await message.answer('Group ' + parts[1].lower() + ' set to ' + parts[2].upper() + '.')

@router.message(Command('filter'))
async def filter_command(message: Message) -> None:
    if not admin(message): return
    raw = (message.text or '').partition(' ')[2].strip()
    if not raw or raw.lower() == 'list':
        rows = list_filters()
        await message.answer('<b>Saved filters</b>\n' + ('\n'.join('• <code>'+escape(k)+'</code> → '+escape(v[:100]) for k,v in rows) if rows else 'No saved filters. Use /filter keyword reply.'))
        return
    if raw.lower().startswith('remove '):
        key = raw[7:].strip(); await message.answer('Filter removed.' if remove_filter(key) else 'No filter found.'); return
    key, sep, response = raw.partition(' ')
    if not sep:
        saved = get_filter(key)
        await message.answer(('<b>'+escape(key)+'</b>\n'+escape(saved)+'\nUpdate: /filter '+escape(key)+' new reply') if saved else ('No reply saved for '+escape(key)+'. Create it with /filter '+escape(key)+' your reply'))
        return
    if len(key) > 48 or not response.strip() or len(response) > 1000: await message.reply('Usage: /filter keyword reply (keyword max 48 chars; reply max 1000 chars)'); return
    add_filter(key, response); await message.answer('Saved reply for <code>'+escape(key)+'</code>. It triggers on an exact matching group message.')

@router.message(Command('competition'))
async def competition(message: Message) -> None:
    await message.answer('🏆 No competition is currently active. Official competition details will be announced in the Telegram community.')
