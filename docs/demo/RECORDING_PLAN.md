# Recording plan

How to turn the [demonstration](DEMO_SCRIPT.md) into a short video. A short recording without sound exists already: [demo.gif](../assets/screenshots/demo.gif), 37 seconds. A video with your own voice is worth more, because it shows that you can explain the project.

## Goal

Two to three minutes. A visitor should understand three things: what the relay does, that it really works, and that you know its limits.

## Preparation

* Use a new user account or a virtual machine, so that no names, mails, bookmarks or files are visible.
* Screen 1920 × 1080, scaling 125 % or more. Terminal text at least 16 points.
* Choose a simple prompt in the terminal, without user and computer name: `PS1='$ '`.
* Notifications off. Close mail, chat and the password manager.
* Set up the lab and try the whole demonstration once.

## Shots

| No. | Seconds | Picture | Say |
|---|---|---|---|
| 1 | 0–15 | README, title and first lines | What it is, and that it is a prototype |
| 2 | 15–35 | Architecture diagram | The way of one request |
| 3 | 35–60 | Dashboard: issue a profile | Access for each device, code shown once |
| 4 | 60–80 | Terminal: request fails. Client: **Connect** | Nothing goes around the relay |
| 5 | 80–110 | Terminal: HTTP, HTTPS, forbidden port | What works and what the server refuses |
| 6 | 110–135 | Dashboard: **Revoke**. Terminal: refused. Client: error | Access ends at once |
| 7 | 135–170 | Known limitations | F-16 and what you would do next |

## Record

* **Ubuntu 24.04:** press Print Screen, choose the video symbol and an area. Without sound.
* **Windows 11:** the Snipping Tool can record an area, with microphone.
* **Both:** [OBS Studio](https://obsproject.com/) records screen and voice.

Record each shot on its own. Then you can repeat one without starting again.

## What must not be visible

Check the finished video picture by picture at these places:

* [ ] unlock codes and passwords, also in **Proxy details** and in `staff.txt`
* [ ] your name, user name, computer name, mail address
* [ ] addresses of your home or work network. `127.0.0.1` and `localhost` are fine.
* [ ] other windows, tabs, bookmarks, notifications

Cover a code with a box before you publish. A blurred text can sometimes be read again.

Never show something that did not happen. If you shorten a waiting time, write it into the picture: "waiting time shortened".

## Publish

| Place | Limits of GitHub |
|---|---|
| Picture or GIF in the repository (`docs/assets/`) | Works in the README. Keep it below 5 MB; GitHub accepts up to 10 MB for an uploaded picture. |
| Video in an issue, a comment or the README editor | MP4 with H.264. 10 MB with a free account, 100 MB with a paid one. |
| Longer video | A video platform. Put a picture with a link into the README. |

After publishing: open the page in a private window, play the video, and read the README next to it. Both must say the same.
