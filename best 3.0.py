from collections import deque

# ---------- Config ----------
HISTORY_MAX = 2000
ALLOWED_FOLLOWERS = {round(x, 1) for x in [i / 10 for i in range(10, 20)]} | {round(x, 1) for x in [i / 10 for i in range(20, 100001)]}  # 1.0-1.9 AND 2.0-10000.0

# ---------- State ----------
history = deque(maxlen=HISTORY_MAX)

# base_state[base] = {'follower': float|None, 'count': int, 'warned': bool}
base_state = {}

# ---------- Helpers ----------
def fmt(x):
    """Format number: decimal for 1.0-1.9, whole number for 2.0+"""
    if 1.0 <= x < 2.0:
        return f"{x:.1f}"  # Decimal format
    else:
        return f"{int(x)}"  # Whole number format

def is_decimal_range(x):
    """Check if number is in decimal range (1.0-1.9)"""
    return 1.0 <= x < 2.0

def reset_all():
    history.clear()
    base_state.clear()
    print("✅ History and patterns cleared.\n")

def show_states():
    if not base_state:
        print("📭 No base patterns currently tracked.\n")
        return
    print("\n📊 Current base → (active follower, count, warned)")
    for b, st in base_state.items():
        f = st['follower']
        print(f"  {fmt(b)} → ({'None' if f is None else fmt(f)}, "
              f"{st['count']}, warned={st['warned']})")
    print()

def colored_text(text, bg_color):
    """Return text with background color using ANSI escape codes"""
    color_codes = {
        'green': '\033[42m',  # Green background
        'blue': '\033[44m',   # Blue background
        'reset': '\033[0m'    # Reset colors
    }
    return f"{color_codes[bg_color]}{text}{color_codes['reset']}"

def show_bases_with_two_occurrences():
    """Display all bases that currently have exactly 2 occurrences"""
    bases_with_two = []
    for base, st in base_state.items():
        if st['follower'] is not None and st['count'] == 2:
            bases_with_two.append((base, st['follower']))
    
    if bases_with_two:
        print("\n🔔 REMINDER - Bases with 2 occurrences (next appearance triggers trade):")
        for base, follower in bases_with_two:
            if is_decimal_range(follower):
                # Decimal - green background
                display_text = f"Decimal base  {fmt(base)}  - - - - > {fmt(follower)}"
                colored_display = colored_text(display_text, 'green')
            else:
                # Whole - blue background
                display_text = f"Whole base  {fmt(base)}  - - - - > {fmt(follower)}"
                colored_display = colored_text(display_text, 'blue')
            print(f"   {colored_display}")
        print()

def undo_last_number():
    """Remove the last number from history and update patterns accordingly"""
    if len(history) == 0:
        print("📭 No numbers to undo.")
        return
    
    # Get the last number
    last_num = history.pop()
    print(f"↩️ Undid last number: {fmt(last_num)}")
    
    # If there are at least 2 numbers now, we need to re-evaluate the last pair
    if len(history) >= 2:
        # Remove the last pair's effect from base_state
        base = history[-2]
        follower = last_num
        
        if base in base_state:
            st = base_state[base]
            # Only adjust if this base was tracking the follower we're removing
            if st['follower'] == follower:
                # Decrease count
                st['count'] = max(0, st['count'] - 1)
                
                # If count becomes 0, reset the tracking
                if st['count'] == 0:
                    st['follower'] = None
                    st['warned'] = False
                    print(f"🔄 Pattern {fmt(base)} → {fmt(follower)} removed (count reset to 0)")
                else:
                    print(f"🔄 Pattern {fmt(base)} → {fmt(follower)} count decreased to {st['count']}")
                    
                # If count becomes 1 after undoing, reset warned flag
                if st['count'] == 1:
                    st['warned'] = False
                    
                # Check if we need to delete the base entry entirely
                if st['follower'] is None and st['count'] == 0:
                    del base_state[base]
                    print(f"🗑️ Base {fmt(base)} removed from tracking")
    
    print(f"📊 History now has {len(history)} number(s)")
    show_states()

# ---------- Core processing ----------
def pre_detection_on_base(num):
    """Detect if the base qualifies for trade consideration."""
    st = base_state.get(num)

    if st and st['follower'] is not None and st['count'] >= 2 and not st.get('warned', False):
        # Determine if this is a decimal or whole trade
        trade_type = "DECIMAL" if is_decimal_range(st['follower']) else "WHOLE"
        print(f"🚨 {trade_type} TRADE HERE: Base {fmt(num)} (expected follower {fmt(st['follower'])}) — "
              f"pattern occurred {st['count']} times already. (This is the base's 3rd appearance)")
        st['warned'] = True

def process_pair(base, follower):
    """Process the completed pair (base → follower) according to strict rules."""
    st = base_state.get(base)

    # Reset base if repeated consecutively (e.g., 1.0 → 1.0 back-to-back)
    if base == follower:
        base_state[base] = {'follower': None, 'count': 1, 'warned': False}
        print(f"🔄 Base {fmt(base)} repeated consecutively. Pattern reset to count=1.")
        return

    # Only track allowed followers; any other cancels old tracking
    if follower not in ALLOWED_FOLLOWERS:
        if st and st['follower'] is not None:
            prev_f, prev_c = st['follower'], st['count']
            if prev_f != follower:
                st['follower'] = None
                st['count'] = 0
                st['warned'] = False
                print(f"❌ Conflict: {fmt(base)} previously had follower {fmt(prev_f)}, now followed by {fmt(follower)}.")
                print(f"🔄 Reset: Base {fmt(base)} → {fmt(prev_f)} cancelled (was {prev_c}).")
        return

    # Ensure state exists
    st = base_state.setdefault(base, {'follower': None, 'count': 0, 'warned': False})

    # Reset if follower changes
    if st['follower'] is not None and st['follower'] != follower:
        prev_f, prev_c = st['follower'], st['count']
        st['follower'] = None
        st['count'] = 0
        st['warned'] = False
        print(f"❌ Conflict: {fmt(base)} previously had follower {fmt(prev_f)}, now followed by {fmt(follower)}.")
        print(f"🔄 Reset: Base {fmt(base)} → {fmt(prev_f)} cancelled (was {prev_c}).")

    # Start new tracking
    if st['follower'] is None:
        st['follower'] = follower
        st['count'] = 1
        st['warned'] = False
        print(f"ℹ️ Pattern {fmt(base)} → {fmt(follower)} now at 1 occurrence.")
    else:
        had_warned = st['warned']
        st['count'] += 1
        count = st['count']

        if had_warned:
            print(f"ℹ️ Pattern {fmt(base)} → {fmt(follower)} now at {count} occurrence(s). "
                  f"(trade was prompted when base appeared)")
            st['warned'] = False
        else:
            print(f"ℹ️ Pattern {fmt(base)} → {fmt(follower)} now at {count} occurrence(s).")

        # Trade at 3rd full occurrence
        if count == 3 and not had_warned:
            trade_type = "DECIMAL" if is_decimal_range(follower) else "WHOLE"
            print(f"🚨 {trade_type} TRADE HERE: Base {fmt(base)} with follower {fmt(follower)} (Occurred 3 times)")

        # Warn at 4th full occurrence
        if count == 4:
            trade_type = "DECIMAL" if is_decimal_range(follower) else "WHOLE"
            print(f"⚠️ DONT TRADE: Base {fmt(base)} with follower {fmt(follower)} reached 4 occurrences.")

# ---------- Main loop ----------
def main():
    print("📌 Pattern detector (allowed followers: 1.0-1.9 AND 2.0-10000.0)")
    print("Type 'show' to view patterns, 'delete' to clear, 'undo' to remove last number, 'q' to quit.\n")

    while True:
        s = input("Enter the next number (or command): ").strip().lower()

        if s == 'q':
            print("Bye.")
            break
        if s == 'delete':
            reset_all()
            continue
        if s == 'show':
            show_states()
            continue
        if s == 'undo':
            undo_last_number()
            continue

        try:
            num = float(s)
        except ValueError:
            print("⚠️ Invalid input. Enter a number or a command.")
            continue

        # Show reminder of bases with 2 occurrences before processing
        show_bases_with_two_occurrences()
        
        pre_detection_on_base(num)

        history.append(num)

        if len(history) >= 2:
            base = history[-2]
            follower = history[-1]
            process_pair(base, follower)

if __name__ == "__main__":
    main()