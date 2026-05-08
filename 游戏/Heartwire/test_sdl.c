#include <stdio.h>
#include "SDL3/SDL.h"

int main() {
    printf("SDL Version: %d.%d.%d\n", 
           SDL_MAJOR_VERSION, SDL_MINOR_VERSION, SDL_PATCHLEVEL);
    return 0;
}
