FOLLOW_UP_STARTERS = (
    "what about",
    "how about",
    "and ",
    "is it",
    "are they",
    "does it",
    "do they",
    "can i",
    "what if",
    "how much is it",
    "which one",
    "what time is it",
)


def build_contextual_query(question: str, previous_messages: list):
    normalized_question = question.strip().lower()

    is_follow_up = normalized_question.startswith(
        FOLLOW_UP_STARTERS
    )

    if not is_follow_up:
        return question

    previous_user_question = next(
        (
            message.content
            for message in reversed(previous_messages)
            if message.role == "user"
        ),
        None
    )

    if not previous_user_question:
        return question

    return (
        f"Previous user question: {previous_user_question}\n"
        f"Current follow-up question: {question}"
    )

def handle_conversational_message(message: str):
    normalized = message.strip().lower()
    normalized = normalized.rstrip("!.,? ")

    greetings = {
        "hi",
        "hello",
        "hey",
        "hey there",
        "good morning",
        "good afternoon",
        "good evening",
        "howdy"
    }

    thanks = {
        "thanks",
        "thank you",
        "thanks a lot",
        "thank you so much"
    }

    goodbyes = {
        "bye",
        "goodbye",
        "see you",
        "see you later"
    }

    if normalized in greetings:
        return (
            "Hello! Welcome to our resort. "
            "I'm your virtual resort assistant. "
            "How can I help you today?"
        )

    if normalized in thanks:
        return (
            "You're welcome! I'm happy to help. "
            "Is there anything else you'd like to know?"
        )

    if normalized in goodbyes:
        return (
            "Goodbye! Thank you for chatting with us. "
            "We hope to welcome you soon!"
        )

    return None