# bot.py
from operator import xor
import os
import random
from sys import int_info

# from random import random
import time
import pathlib
import asyncio
import datetime
from datetime import date, datetime
from itertools import cycle
import math
import json
import csv
# import pygsheets


import discord
from discord import channel
from discord.ext import commands, tasks
from dotenv import load_dotenv
from PIL import Image, ImageSequence, ImageDraw, ImageFont, ImageOps, ImageColor
from io import BufferedIOBase, BytesIO

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from geopy.geocoders import Nominatim
import pycountry
import threading
import signal
from contextlib import contextmanager

load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')
GUILD = os.getenv('DISCORD_GUILD')


#initialize bot
bot = commands.Bot(command_prefix='!', case_insensitive=True)
print('Running...')

dir_path = os.path.dirname(os.path.realpath(__file__))


global driver_instances
driver_instances = []
global website_url
global driver_flag
global driver
global views
global view_save_path
views = []
global viewCount
viewCount = 0
global links
links = []

website_url = "https://mapcrunch.com/"
view_save_path = dir_path + "/ggViews/view_snapshot"


def remove_element_by_id(driver, element_id):
    script = f"document.getElementById('{element_id}').remove();"
    driver.execute_script(script)


def loadDriver():
    global driver_instances
    global website_url
    global driver_flag
    global driver
    global views
    global viewCount
    global links
    
    try: 
        print('Refreshing')
        driver.refresh()
        print('Driver uploaded')
        btn_enter = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, 'go-button')))
        btn_enter.click()
        remove_element_by_id(driver, "menu")
        remove_element_by_id(driver, "topbar")
        remove_element_by_id(driver, "bottom-box")
        remove_element_by_id(driver, "social")
        remove_element_by_id(driver, "options-panel")
        remove_element_by_id(driver, "info-box")
        time.sleep(5) # Maybe could be made more accurate to when the page properly loads
        # Get permlink that contains the lat and long
        geolocator = Nominatim(user_agent="my_app")
        permLink = driver.execute_script(f'return getPermLink()')
        links.append(permLink)
        # Parse lat and long
        parsedSTR = str(permLink).replace('http://www.mapcrunch.com/p/','').split('_')
        latitude = parsedSTR[0]
        longitude = parsedSTR[1]

        # Reverse geocode to get location details
        location = geolocator.reverse((latitude, longitude), exactly_one=True, language = 'en')
        if location:
            country = location.raw.get('address', {}).get('country', 'Country not found')
            print("Country:", country)
            if country == 'Country not found':
                return
        else:
            print("Location details not found")
            return
        driver_instances.append(country)
        # print(viewCount)
        driver.save_screenshot(view_save_path+str(viewCount)+'.png')
        # Crop bottom part
        def cropImg(path):
            img = Image.open(path)
            cropped_img = img.crop((0,0,img.width,img.height-105))
            cropped_img.save(path)
        cropImg(view_save_path+str(viewCount)+'.png')
        
        # Select the center of the window
        window_width = driver.execute_script("return window.innerWidth;")
        window_height = driver.execute_script("return window.innerHeight;")
        center_x = window_width/2
        center_y = window_height/2
        actions = ActionChains(driver)
        actions.move_by_offset(center_x, center_y).context_click().move_by_offset(-center_x, -center_y).perform()
        for i in range(5):
            actions.send_keys(Keys.SUBTRACT).perform()
            time.sleep(0.1)
        views.append(view_save_path+str(viewCount)+'.png')
        viewCount = viewCount + 1
        def panImage(currentDriver, direction):
            global viewCount
            inputKey = ''
            if direction == "left":          
                inputKey = 'A'
            elif direction == "right":
                inputKey = 'D'


            actions = ActionChains(currentDriver)
            actions.key_down(inputKey).perform()
            time.sleep(1)
            actions.key_up(inputKey).perform()
            # print(viewCount)
            currentDriver.save_screenshot(view_save_path+str(viewCount)+'.png')
            cropImg(view_save_path+str(viewCount)+'.png')
            views.append(view_save_path+str(viewCount)+'.png')
            viewCount = viewCount + 1
            time.sleep(5)
        
        for _ in range(4):
            print('Panning')
            panImage(driver, 'left')

        
        print(f'Instance {len(driver_instances)} preloaded')
        driver_flag = False
    except Exception as e:
        print("An error occurred:", e)
        driver.quit()



def preloadDriverInstances():
    global driver_instances
    global driver
    global driver_flag
    count_instances = 0
    driver_flag = True
    service = Service("C:\Python\Python39\Scripts\chromedriver.exe")
    options = webdriver.ChromeOptions()
    options.add_experimental_option('excludeSwitches', ['enable-logging'])
    # options.add_argument(f'--window-size=1024,768')
    options.add_argument(f'--window-size=1920,1040')
    options.add_argument('--headless=new')
    options.add_argument('--ignore-certificate-errors')
    # options.add_argument('--ignore-certificate-errors')
    # options.add_argument('--disable-gpu')
    options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/95.0.4638.69 Safari/537.36')
    # options.add_argument('--headless=new')  # Run Chrome in headless mode (no GUI)
    driver = webdriver.Chrome(service = service, options=options)
    driver.get(website_url)
    print('Driver uploaded')
    
    while True:
    # for _ in range(100):
        if count_instances < 5:
            print("Preloading")
            loadDriver()

        count_instances = len(driver_instances)
        time.sleep(5)


@bot.event
async def on_ready():
    background_thread = threading.Thread(target=preloadDriverInstances, daemon =True)
    background_thread.start()
    print('Bot is ready.')
    await bot.change_presence(activity=discord.Game(name='Testing'))


@bot.command(name = 'gg',help = 'Play geoguessr country guess!')
async def gg(ctx):
    global driver_instances
    global views
    global links
    gameCh = ctx.channel
    if len(driver_instances) == 0:
        await ctx.send('Please try again later when more maps are loading.')
        return
    # Pull a driver instance and remove it from the list with pop()
    country = driver_instances[0]
    link = links[0]
    print(country)
    driver_instances.pop(0)
    links.pop(0)
    currentViews = views[0:5]
    print(currentViews)
    print(f'currentViews: {len(currentViews)}')

    async def panImage(tmessage, index, message):
        new_embed = discord.Embed(color = discord.Colour.blue())
        new_embed.set_image(url = tmessage[index].url)
        await message.edit(embed = new_embed)

    snap1 = discord.File(currentViews[0])
    message = await ctx.send(file = snap1)

    # Attachments: Edit the image with a new view every 3 seconds
    tmessage = []
    secret_channel = bot.get_channel(920586967404671017)
    for _ in currentViews:
        
        tempFile = discord.File(_)
        temp_message = await secret_channel.send(file = tempFile)
        tmessage.append(temp_message.attachments[0])
    await message.add_reaction('◀️')
    # await message.add_reaction('🔽')
    # await message.add_reaction('🔼')
    await message.add_reaction('▶️')

    tmessageIndex = 0

    message_completed = asyncio.Event()
    async def wait_for_reaction(tmessageIndex):
        def check(reaction, user):
            return not user.bot
        reaction = None

        while not message_completed.is_set():            
            try:
                reaction, user = await bot.wait_for('reaction_add', timeout = 300.0, check = check)
                if str(reaction) == '◀️':
                    tmessageIndex = tmessageIndex+1
                    if tmessageIndex > len(tmessage)-1:
                        tmessageIndex = 0
                elif str(reaction) == '▶️':
                    tmessageIndex = tmessageIndex-1
                    if tmessageIndex < 0:
                        tmessageIndex = len(tmessage)-1
                await panImage(tmessage, tmessageIndex, message)
                
                    # await panImage(currentDriver, "right", message)
                await message.remove_reaction(reaction, user)
            except:
                break
    async def wait_for_message():
        def check_message(m):
            return m.channel == gameCh
        while True:
            try:
                user_message = await bot.wait_for('message', timeout = 300.0, check = check_message)
                m = str(user_message.content).lower().replace(" ","")
                # await ctx.send(m)
                if m == country.lower().replace(" ",""):
                    await ctx.send(f'Correct!\n{link}')
                    print(len(currentViews))
                    for item in currentViews:
                        print(f'Removing {item}')
                        os.remove(item)
                        views.pop(0)
                        
                        
                        await asyncio.sleep(0.3)

                    message_completed.set()
                    await message.clear_reactions()
                    return
                elif m == "end":
                    await user_message.channel.send(f'Game Over. The country was {country}.\n{link}')
                    await message.clear_reactions()
                    for _ in currentViews:
                        print(f'Removing {_}')
                        
                        os.remove(_)
                        views.pop(0)

                        await asyncio.sleep(0.3)

                    return
            except:
                break
    results = await asyncio.gather(wait_for_reaction(tmessageIndex), wait_for_message())

    await message.clear_reactions()
    for _ in currentViews:
        print(f'Removing {_}')
        os.remove(_)
        views.pop(0)
        await asyncio.sleep(0.3)


    

@bot.command(name = 'quit', help = 'Quit (Admin command)')
async def quit(ctx):
    global driver
    global driver_flag
    global driver_instances
    global views
    for _ in views:
        os.remove(_)
    if driver_flag == True:
        print('Driver running')
        driver.quit()
    await ctx.send('Shutting down')
    await bot.logout()

@bot.command(name = 'countries', help = 'Countries')
async def countries(ctx, *args):

    countryList = []
    file_path = dir_path + '/countries.txt'
    with open(file_path, 'r') as file:
        for line in file:
            line = line.strip()
            countryList.append(line)
    countryList = sorted(countryList)
    
    if args:
        scanCountry = ''
        newCountryList = []
        for arg in args:
            scanCountry = scanCountry + arg
        for count in countryList:
            if count.lower().startswith(scanCountry.lower()):
                newCountryList.append(count)
        countryList = newCountryList

    pages = []
    countryCount = 0
    pageLimit = 10
    pageCount = 1
    while True:
        while countryCount < pageLimit:
            desc = '\n'.join(countryList[countryCount:pageLimit])
            page = discord.Embed(title = f'Page {pageCount}', color = discord.Colour.blue())
            page.add_field(name = '** **', value = desc, inline = True)
            countryCount = pageLimit
            pageLimit = pageLimit + 10
            if countryCount >= len(countryList):
                pages.append(page)
                break
            desc = '\n'.join(countryList[countryCount:pageLimit])
            page.add_field(name = '** **', value = desc)
            pages.append(page)
            countryCount = pageLimit
            pageLimit = pageLimit + 10
            pageCount = pageCount + 1
            if countryCount >= len(countryList):
                pageCount = pageCount - 1
                break
        break
    pageCount = pageCount - 1
    
    message = await ctx.send(embed = pages[0])
    await message.add_reaction('⏮')
    await message.add_reaction('◀')
    await message.add_reaction('▶')
    await message.add_reaction('⏭')

    def check(reaction, user):
        return user == ctx.author

    i = 0
    reaction = None

    while True:
        if str(reaction) == '⏮':
            i = 0
            await message.edit(embed = pages[i])
        elif str(reaction) == '◀':
            if i > 0:
                i -= 1
                await message.edit(embed = pages[i])
        elif str(reaction) == '▶':
            if i < pageCount:
                i += 1
                await message.edit(embed = pages[i])
        elif str(reaction) == '⏭':
            i = pageCount
            await message.edit(embed = pages[i])
        
        try:
            reaction, user = await bot.wait_for('reaction_add', timeout = 30.0, check = check)
            await message.remove_reaction(reaction, user)
        except:
            break

    await message.clear_reactions() 

    return

@bot.command(name = 'uwu', help = 'uwu the user')
async def uwu(ctx, user: discord.Member = None):
    if user == None:
        user = ctx.author

    keyboard = Image.open('uwu.gif')

    asset = user.avatar_url_as(format='png', size = 128)
    data = BytesIO(await asset.read())
    pfp = Image.open(data)
    pfp.thumbnail((128,128), Image.ANTIALIAS)
    mask = Image.open('uwumask.png')
    A = mask.getchannel('A')
    newA = A.point(lambda i: 100 if i>0 else 0)
    mask.putalpha(newA)
    # mask.putalpha(127)
    # pfp.paste(mask, (0,0), mask)
    frames = []
    for frame in ImageSequence.Iterator(keyboard):
        frame = frame.copy()
        frame=frame.convert('RGBA')
        pfp.paste(frame, (0,0), frame)
        pfp.paste(mask, (0,0), mask)
        pfp.save('profile.png')
        frames.append(pfp)
        pfp = Image.open(data)
        pfp.thumbnail((128,128), Image.ANTIALIAS)
    frames[0].save('profile.gif', save_all=True, append_images=frames[1:], duration=250, loop=0)
    await ctx.send(file = discord.File("profile.gif"))


CHANNEL_ID = [1150867592454606848,1151981633990312016]
CSV_FILE = 'embed_titles.csv'
def title_exists(title):
    """Check if the title exists in the CSV file."""
    with open(CSV_FILE, 'r', newline='') as csvfile:
        reader = csv.reader(csvfile)
        for row in reader:
            if title in row[0]:
                return True, row[1]
    return False, None

@bot.event
async def on_message(message):
    await bot.wait_until_ready()
    if "downforacross.com/" in str(message.content):
        await asyncio.sleep(3)
        if message.channel.id in CHANNEL_ID and not message.author.bot:
            for embed in message.embeds:
                exists, date_found = title_exists(embed.title)
                # Scan for title if it was linked already
                if not exists:
                    await message.add_reaction('📔')
                    current_date = datetime.now().strftime('%B %d, %Y')
                    # Write new crossword title
                    with open(CSV_FILE, 'a', newline='') as csvfile:
                        writer = csv.writer(csvfile)
                        writer.writerow([embed.title,current_date])
                else:
                    await message.reply(f'This crossword was previously linked in this channel on {date_found}')
    await bot.process_commands(message)

@bot.command(name = 'xwordcount', help = 'How many crosswords we\'ve done')
async def quit(ctx):
    with open(CSV_FILE, 'r') as csvfile:
        # Create a CSV reader object
        csv_reader = csv.reader(csvfile)
        # Use a for loop to iterate through each row and count them
        row_count = sum(1 for row in csv_reader)
        await ctx.send(f'We have solved {row_count} crosswords together!')

bot.run(TOKEN)
