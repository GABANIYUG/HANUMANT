import os
from dotenv import load_dotenv
from datetime import datetime
from urllib.parse import quote_plus
import speech_recognition as sr
import webbrowser
import pyttsx3
import musicLibrary
import requests
from openai import OpenAI
from gtts import gTTS
import pygame
from tavily import TavilyClient
import pyautogui
import psutil

load_dotenv()

recognizer = sr.Recognizer()
newsapi = os.getenv("NEWS_API_KEY")
Groq_API_KEY = os.getenv("GROQ_API_KEY")
tavily_api_key = os.getenv("TAVILY_API_KEY")

def speak_old(text):
    engine = pyttsx3.init()
    engine.say(text)
    engine.runAndWait()


def speak(text):
    tts = gTTS(text)
    tts.save('temp.mp3') 
    
    # Initialize pygame mixer
    pygame.mixer.init()
    
    # Load the mp3 file
    pygame.mixer.music.load('temp.mp3')
    
    # Play the MP3 file
    pygame.mixer.music.play()
    
    # Keep the programe running untill the music stops playing
    while pygame.mixer.music.get_busy():
        pygame.time.Clock().tick(10)
    
    pygame.mixer.music.unload()    
    os.remove('temp.mp3')    

#Groq client           
client = OpenAI(
    api_key=Groq_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)

#Travily client
tavily = TavilyClient(api_key=tavily_api_key)
messages = [
    {
        "role": "system",
        "content": (
            "You are HANUMANT, an intelligent AI assistant. Answer naturally and keep responses concise because. they will be spoken aloud. Give me short responses."
        )
    }
]

def search_web(query):
    try:
        response = tavily.search(
            query=query,
            search_depth="advanced",
            max_results=5
        )

        results = ""

        for result in response["results"]:
            results += (
                f"Title: {result['title']}\n"
                f"Content: {result['content']}\n\n"
            )

        return results

    except Exception as e:
        print(e)
        return None
    
def summarizeWebResult(user_query, web_text):
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are HANUMANT. The user asked a question.\n"
                    "You have been provided with live web search results.\n"
                    "Answer ONLY using those results.\n"
                    "Give a short spoken answer.\n"
                    "If there are multiple viewpoints, summarize them naturally."
                )
            },
            {
                "role": "user",
                "content": f"""
                User asked:
                   {user_query}

                Latest search results:

                   {web_text}
                """
            }
        ]
    )

    return response.choices[0].message.content

def aiProcess(command):
    messages.append({"role": "user", "content": command})

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=messages
        )
    except Exception:
        return "Sorry, I couldn't connect to my AI service."

    reply = response.choices[0].message.content

    messages.append({"role": "assistant", "content": reply})
    
    #storing the history
    if len(messages) > 11:
       messages[:] = [messages[0]] + messages[-10:]

    return reply

        
def needs_web_search(command):
    keywords = [
        "latest",
        "today",
        "current",
        "recent",
        "yesterday",
        "score",
        "weather",
        "price",
        "stock"
    ]

    command = command.lower()

    return any(keyword in command for keyword in keywords)


def processCommand(c):
    if "open google" in c.lower():
        webbrowser.open("https://google.com")   
    elif "open youtube" in c.lower():
        webbrowser.open("https://youtube.com")   
    elif "open facebook" in c.lower():
        webbrowser.open("https://facebook.com")   
    elif "open linkedin" in c.lower():
        webbrowser.open("https://linkedin.com")   
    elif "open instagram" in c.lower():
        webbrowser.open("https://instagram.com") 
    elif c.lower().startswith("play"):
        song = c.lower().replace("play ", "").strip()
        print("Song:", song)  # For debugging

        if song in musicLibrary.music:
            webbrowser.open(musicLibrary.music[song])
        else:
            speak("Sorry, I couldn't find that song.") 
                    
    elif "search google for" in c.lower():
        query = c.lower().replace("search google for","").strip()
        query = query.replace(" ","+")
        webbrowser.open(
            f"https://www.google.com/search?q={query}"
        )

        speak(f"Searching Google for {query}")
    
    elif "search youtube for" in c.lower():
        query = c.lower().replace("search youtube for","").strip()
        query = query.replace(" ","+")
        webbrowser.open(
            f"https://www.youtube.com/results?search_query={query}"
        )

        speak(f"Searching youtube for {query}")
        
    elif needs_web_search(c):
        web_text = search_web(c)

        if web_text:
            output = summarizeWebResult(c, web_text)
            speak(output)
        else:
            speak("Sorry, I couldn't search the web.")
            
    elif "news" in c.lower():
        r = requests.get(f"https://newsapi.org/v2/top-headlines?country=in&apiKey={newsapi}")
        if r.status_code == 200:
            # Parse the JSON response
            data = r.json()
            
            # Extarct the articles
            articles = data.get('articles', [])
            
            # Print headlines
            for article in articles:
                speak(article['title'])
        
    elif ("time" in c.lower() or "what time" in c.lower() or "current time" in c.lower()):
        current_time = datetime.now().strftime("%I:%M %p")
        speak(f"The time is {current_time}")   
        
    elif "screenshot" in c.lower():
        screenshot = pyautogui.screenshot()
        filename = datetime.now().strftime("%Y%m%d_%H%M%S") + ".png"
        screenshot.save(filename)
        speak("Screenshot saved.")
        
    elif "battery percentage" in c.lower():
        battery = psutil.sensors_battery()
        
        if battery:
            speak(f"The battery percentage is at {battery.percent} percent.")
        else:
            speak("I couldn't detect the battery.")       
                          
    else:
       output = aiProcess(c)
       speak(output)                  

if __name__ == "__main__":
    speak("Initializing HANUMANT.....")

    assistant_active = False
    r = sr.Recognizer()

    while True:
        try:
            with sr.Microphone() as source:
                if not assistant_active:
                    print("Listening for wake word...")
                else:
                    print("HANUMANT Active... Listening for command...")

                audio = r.listen(source, timeout=5, phrase_time_limit=10)

            text = r.recognize_google(audio).lower()
            print("You said:", text)

            # Waiting for wake word
            if not assistant_active:
                if text == "hanumant":
                    assistant_active = True
                    speak("Yeah Bro")
                continue

            # Deactivate commands
            if text in [
                "sleep",
                "go to sleep",
                "deactivate",
                "stop listening",
                "goodbye",
                "bye"
            ]:
                speak("Okay Bro. Going to sleep.")
                assistant_active = False
                continue

            # Process normal commands
            processCommand(text)

        except sr.WaitTimeoutError:
            continue

        except Exception as e:
            print(f"Error: {e}")     
