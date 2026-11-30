
|  VMID |      HOSTNAME     |               IP               | CORES |  RAM  | ?PRIVILEGED | ?GPU-PASSTHROUGH |                       MOUNTS                       |
| :---: | :---------------: | :----------------------------: | :---: | :---: | :---------: | :--------------: | :------------------------------------------------: |
|  100  |        AMP        |              DHCP              |   8   |  12GB |      No     |        No        |                         --                         |
|  105  |      PI-Hole      |        `192.168.1.209`         |   1   | 512MB |      No     |        No        |                         --                         |
|  106  |      OpenWRT      | `192.168.1.150` / `10.50.50.1` |   16  |  2GB  |      No     |        No        |                         --                         |
|  107  |       sonarr      |         `10.50.50.112`         |   2   |  1GB  |      No     |        No        | `/mnt/SSD1`, `/mnt/HDD1`, `/mnt/HDD2`, `/mnt/HDD3` |
|  108  |       radarr      |         `10.50.50.156`         |   2   |  1GB  |      No     |        No        | `/mnt/SSD1`, `/mnt/HDD1`, `/mnt/HDD2`, `/mnt/HDD3` |
|  109  |      prowlarr     |         `10.50.50.215`         |   2   |  1GB  |      No     |        No        | `/mnt/SSD1`, `/mnt/HDD1`, `/mnt/HDD2`, `/mnt/HDD3` |
|  110  |      homepage     |         `10.50.50.205`         |   2   |  4GB  |      No     |        No        |                         --                         |
|  111  |     uptimekuma    |         `192.168.1.11`         |   1   |  1GB  |      No     |        No        |                         --                         |
|  112  |       byparr      |         `10.50.50.176`         |   2   |  2GB  |      No     |        No        |                         --                         |
|  114  |       seerr       |         `192.168.1.96`         |   4   |  4GB  |      No     |        No        |                         --                         |
|  115  |     syncthing     |        `192.168.1.223`         |   2   |  2GB  |      No     |        No        |                         --                         |
|  116  |        plex       |        `192.168.1.111`         |   8   |  12GB |      No     |       Yes        | `/mnt/HDD1`, `/mnt/HDD2`, `/mnt/SSD1`, `/mnt/HDD3` |
|  117  |       tdarr       |        `192.168.1.152`         |   6   |  6GB  |      No     |       Yes        | `/mnt/HDD1`, `/mnt/HDD2`, `/mnt/SSD1`, `/mnt/HDD3` |
|  118  |      tautulli     |        `192.168.1.165`         |   2   |  1GB  |      No     |        No        |                         --                         |
|  119  |    cloudflared    |        `192.168.1.231`         |   1   | 512MB |      No     |        No        |                         --                         |
|  120  |     authentik     |        `192.168.1.246`         |   4   |  8GB  |      No     |        No        |               `/opt/authentik-data`                |
|  121  |       wizarr      |         `192.168.1.81`         |   1   |  1GB  |      No     |        No        |                         --                         |
|  122  |    qbittorrent    |         `10.50.50.207`         |   4   |  4GB  |      No     |        No        | `/mnt/SSD1`, `/mnt/HDD1`, `/mnt/HDD2`, `/mnt/HDD3` |
|  123  | crafty-controller |              DHCP              |   8   |  14GB |      No     |        No        |                         --                         |
|  125  |     prometheus    |              DHCP              |   1   |  2GB  |      No     |        No        |                         --                         |
|  126  |      grafana      |              DHCP              |   1   | 512MB |      No     |        No        |                         --                         |
|  127  |        Wolf       |              DHCP              |   10  |  12GB |     Yes     |       Yes        |                         --                         |
|  128  |     unpackerr     |         `10.50.50.113`         |   1   | 512MB |      No     |        No        |                    `/mnt/SSD1`                     |
|  129  |       tunarr      |        `192.168.1.232`         |   5   |  4GB  |      No     |       Yes        |                         --                         |
|  130  |      sportarr     |         `10.50.50.197`         |   2   |  2GB  |      No     |        No        |              `/mnt/HDD3`, `/mnt/SSD1`              |
|  132  |     cleanuparr    |         `10.50.50.177`         |   2   |  1GB  |      No     |        No        |                         --                         |
|  133  |     netronome     |         `192.168.1.30`         |   2   | 512MB |      No     |        No        |                         --                         |
|  134  |   rustdeskserver  |         `192.168.1.37`         |   1   | 512MB |      No     |        No        |                         --                         |
|  135  |      scrutiny     |        `192.168.1.109`         |   2   |  1GB  |      No     |        No        |                         --                         |
|  136  |        ntfy       |         `192.168.1.76`         |   1   | 512MB |      No     |        No        |                         --                         |
|  137  |     tailscale     |         `192.168.1.14`         |   1   | 512MB |      No     |        No        |                         --                         |
|  138  |     recyclarr     |        `192.168.1.194`         |   1   | 512MB |      No     |        No        |                         --                         |
|  139  |       kometa      |        `192.168.1.106`         |   2   | 1.5GB |      No     |        No        |                         --                         |
|  140  |    vaultwarden    |        `192.168.1.161`         |   1   | 512MB |      No     |        No        |                         --                         |
|  141  |       beszel      |         `192.168.1.49`         |   1   | 512MB |      No     |        No        |                         --                         |
