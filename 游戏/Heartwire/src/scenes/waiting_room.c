/**
 * 候诊室场景
 */

#include "scenes.h"
#include <stdlib.h>

static void waiting_room_init(Scene* scene) {
    scene->data = calloc(1, sizeof(WaitingRoomData));
}

static void waiting_room_update(Scene* scene, float dt) {}

static void waiting_room_render(Scene* scene) {
    SDL_SetRenderDrawColor(g_engine->renderer, 25, 20, 20, 255);
    SDL_RenderClear(g_engine->renderer);
    render_text("候诊室 - 待实现", (Vec2){WINDOW_WIDTH/2 - 60, WINDOW_HEIGHT/2}, 
        (Color){100, 100, 120, 180}, 16);
}

static void waiting_room_handle_event(Scene* scene, SDL_Event* event) {
    if (event->type == SDL_EVENT_KEY_DOWN && event->key.key == SDLK_ESCAPE) {
        scenes_transition_to(SCENE_MAIN_MENU);
    }
}

static void waiting_room_cleanup(Scene* scene) { if (scene->data) free(scene->data); }

Scene* scene_waiting_room_create(void) {
    Scene* s = calloc(1, sizeof(Scene));
    strcpy(s->name, "waiting_room");
    s->init = waiting_room_init;
    s->update = waiting_room_update;
    s->render = waiting_room_render;
    s->handle_event = waiting_room_handle_event;
    s->cleanup = waiting_room_cleanup;
    return s;
}
