import logging
from services.session_services import create_user_id,create_conversation_id
logger=logging.getLogger(__name__)


def get_or_create_user_id(cookies):
    print("Ready,",cookies.ready())
    logger.info("checking for cookie readyness")
    if not cookies.ready():
        logger.warning("cookie is not ready")
        return None
    user_id=cookies.get("user_id")
    print("user_id=",user_id)
    if user_id:
        return user_id
    user_id=create_user_id()
    logger.info("user id created")
    print("new user id=",user_id)
    cookies["user_id"]=user_id
    cookies.save()
    logger.info("cookie saved succesfully")
    return user_id

def create_or_get_converstaion_id(cookies):
    print("ready",cookies.ready())
    if not cookies.ready():
        logger.warning("cookie is not ready")
        return None,False
    conversation_id=cookies.get("conversation_id")
    if conversation_id:
        return conversation_id,False
    conversation_id=create_conversation_id()
    # create_conversation(user_id,cookies)
    cookies["conversation_id"]=conversation_id
    cookies.save()
    return conversation_id,True


