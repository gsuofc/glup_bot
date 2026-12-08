import os
import json
import random
from collections import deque

MEDIA_LINKS = 'images/media_links_2.json'
REPEAT_PERCENT = 0.3

all_messages = {
    "unsorted_messages":[],
    "global_messages":[],
    "restricted_messages":[],
    "removed_messages":[],
    "already_seen":[],
}

already_seen = set()
recently_seen_global = deque()
recently_seen_restricted = deque()

def addMessage(media_url, message_data, message_url_prefix):
    url_without_qmark = media_url.split("?")[0]

    new_message_dict = {
        "media_url":url_without_qmark,
        "message_data":message_data,
        "author_name":message_data["author"]["name"],
        "post_url":message_url_prefix+"/"+message_data["id"]
    }

    if url_without_qmark not in already_seen:
        all_messages["unsorted_messages"].append(new_message_dict)
        already_seen.add(url_without_qmark)
        return(1)
    else:
        return(0)

def intake_json_file(filename):
    try:
        with open(filename, 'r') as file:
            root = json.load(file)
            messages = root["messages"]

            message_url_prefix = "https://discord.com/channels/"+root["guild"]["id"] + "/" + root["channel"]["id"]

            embedCount=0
            attachCount=0
            for message in messages:
                # each attachment + any embeds
                attachments = message["attachments"]
                embeds = message["embeds"]
                for attachment in attachments:
                    attachCount+=addMessage(attachment["url"],message,message_url_prefix)
                for embed in embeds:
                    if embed["url"]:
                        if embed["url"].startswith("https://cdn.discordapp.com/attachments/"):
                            embedCount+=addMessage(embed["url"],message,message_url_prefix)
                if "forwardedMessage" in message:
                    attachments_fwd = message["forwardedMessage"]["attachments"]
                    embeds_fwd = message["forwardedMessage"]["embeds"]
                    for attachment in attachments_fwd:
                        attachCount+=addMessage(attachment["url"],message,message_url_prefix)
                    for embed in embeds_fwd:
                        if embed["url"]:
                            if embed["url"].startswith("https://cdn.discordapp.com/attachments/"):
                                embedCount+=addMessage(embed["url"],message,message_url_prefix)
                                
            print(f"Found {attachCount} and {embedCount}")
            # delete file
            os.remove(filename)
    except FileNotFoundError:
        print(f"Error: {filename} not found.")
    except json.JSONDecodeError:
        print(f"Error: {filename} is not a valid JSON file.")

def init_rnd_image():
    # See if the json of images exists, if not create it
    global all_messages
    global already_seen
    try:
        with open(MEDIA_LINKS, 'r') as file:
            all_messages = json.load(file)
            already_seen = set(all_messages["already_seen"])
    except FileNotFoundError:
        print(f"Error: {MEDIA_LINKS} not found.")
    except json.JSONDecodeError:
        print(f"Error: {MEDIA_LINKS} is not a valid JSON file.")

    # If there is a .json file in intake/, read it and add the links to the list, then delete the file
    for filename in os.listdir('intake/'):
        if filename.endswith('.json'):
            intake_json_file(os.path.join('intake/', filename))

    # Now that we have read the file, save it
    with open(MEDIA_LINKS, "w") as file:
        all_messages["already_seen"] = list(already_seen)
        json.dump(all_messages, file, indent=4)


def get_rnd_image(level=0):
    """
    Levels:
    0 = public
    1 = public + private + unsorted
    2 = unsorted
    """
    global all_messages

    message_pool = []
    if level==0:
        message_pool = all_messages["global_messages"]
    elif level==1:
        message_pool = all_messages["global_messages"] + all_messages["restricted_messages"] + all_messages["unsorted_messages"] 
    elif level==2:
        message_pool = all_messages["unsorted_messages"] 

    if len(message_pool)<1:
        return (None,None,None)

    message = []

    while True:
        message = random.choice(message_pool)
        """
        new_message_dict = {
                "media_url":media_url,
                "message_data":message_data,
                "author_name":message_data["author"]["name"],
                "post_url":message_url_prefix+"/"+message_data["id"]
            }
        """
        # Accept only images
        #if message["media_url"].lower().endswith((".mp4", ".webm", ".mov")):
            #break
        # Avoid repeat images
        if level==0:
            if not message["media_url"] in recently_seen_global:
                break
        elif level==1:
            if not message["media_url"] in recently_seen_restricted:
                break
        else:
            break

    # Add rolled image to queue
    if level==0:
        recently_seen_global.append(message["media_url"])
        if len(message_pool)*REPEAT_PERCENT<len(recently_seen_global):
            recently_seen_global.popleft()
    elif level==1:
        recently_seen_restricted.append(message["media_url"])
        if len(message_pool)*REPEAT_PERCENT<len(recently_seen_restricted):
            recently_seen_restricted.popleft()
    
    return (message["media_url"],message["author_name"],message["post_url"])

def sort_img(url,level):
    for message in all_messages["unsorted_messages"]:
        if message["media_url"]==url:
            if level==0:
                all_messages["global_messages"].append(message)
            elif level==1:
                all_messages["restricted_messages"].append(message)
            elif level==2:
                all_messages["removed_messages"].append(message)
            all_messages["unsorted_messages"].remove(message)
            with open(MEDIA_LINKS, "w") as file:
                all_messages["already_seen"] = list(already_seen)
                json.dump(all_messages, file, indent=4)
            return True

    return False

def get_category_sizes():
    return (len(all_messages["unsorted_messages"]),len(all_messages["global_messages"]),len(all_messages["restricted_messages"]),len(all_messages["removed_messages"]))