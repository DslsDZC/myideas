/**
 * 心门场景
 */

#include "scenes.h"
#include <stdlib.h>

static void heart_door_init(Scene* scene) {
    scene->data = calloc(1, 32);
}

static void heart_door_update(Scene* scene, float dt) {}

static void heart_door_render(Scene* scene) {
    SDL_SetRenderDrawColor(g_engine->renderer, 30, 15, 25, 255);
    SDL_RenderClear(g_engine->renderer);
    render_text("心门 - 待实现", (Vec2){WINDOW_WIDTH/2 - 50, WINDOW_HEIGHT/2}, 
        (Color){100, 100, 120, 180}, 16);
}

static void heart_door_handle_event(Scene* scene, SDL_Event* event) {
    if (event->type == SDL_EVENT_KEY_DOWN && event->key.key == SDLK_ESCAPE) {
        scenes_transition_to(SCENE_MAIN_MENU);
    }
}

static void heart_door_cleanup(Scene* scene) { if (scene->data) free(scene->data); }

Scene* scene_heart_door_create(void) {
    Scene* s = calloc(1, sizeof(Scene));
    strcpy(s->name, "heart_door");
    s->init = heart_door_init;
    s->update = heart_door_update;
    s->render = heart_door_render;
    s->handle_event = heart_door_handle_event;
    s->cleanup = heart_door_cleanup;
    return s;
}
