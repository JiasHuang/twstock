# twstock

## Requirements

sudo apt install apache2
sudo a2enmod cgid

<Directory /var/www/html/twstock>
        Options +ExecCGI
        AddHandler cgi-script .py
</Directory>

# fonts

sudo cp fonts/* /usr/share/matplotlib/mpl-data/fonts/ttf/
rm ~/.cache/matplotlib

# group
sudo chgrp www-data /var/www/html/twstock -R
useradd -g www-data username


